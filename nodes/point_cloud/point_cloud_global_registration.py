"""Feature-based global alignment of Open3D point clouds."""
import bpy
import numpy as np
from mathutils import Matrix
from bpy.props import FloatProperty, IntProperty, EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def prepare_cloud(cloud, voxel):
    if not np.isfinite(np.asarray(cloud.points)).all():
        raise ValueError('Point coordinates must be finite')
    sampled = cloud.voxel_down_sample(voxel)
    if len(sampled.points) < 4:
        raise ValueError('At least four points must remain after voxel sampling')
    sampled.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=2*voxel, max_nn=30))
    sampled.normalize_normals()
    feature = o3d.pipelines.registration.compute_fpfh_feature(
        sampled, o3d.geometry.KDTreeSearchParamHybrid(radius=5*voxel, max_nn=100))
    return sampled, feature


def global_register(source, target, voxel, factor, method, iterations, confidence, mutual):
    if not np.isfinite(voxel) or voxel <= 0 or not np.isfinite(factor) or factor <= 0:
        raise ValueError('Voxel Size and Distance Factor must be positive and finite')
    if iterations < 1 or not 0 < confidence <= 1:
        raise ValueError('Invalid convergence criteria')
    reg = o3d.pipelines.registration
    a, af = prepare_cloud(source, voxel)
    b, bf = prepare_cloud(target, voxel)
    distance = voxel * factor
    if method == 'RANSAC':
        result = reg.registration_ransac_based_on_feature_matching(
            a, b, af, bf, mutual, distance,
            reg.TransformationEstimationPointToPoint(False), 3,
            [reg.CorrespondenceCheckerBasedOnEdgeLength(0.9),
             reg.CorrespondenceCheckerBasedOnDistance(distance)],
            reg.RANSACConvergenceCriteria(iterations, confidence))
    else:
        result = reg.registration_fgr_based_on_feature_matching(
            a, b, af, bf,
            reg.FastGlobalRegistrationOption(maximum_correspondence_distance=distance,
                                              iteration_number=iterations))
    aligned = o3d.geometry.PointCloud(source)
    aligned.transform(result.transformation)
    # Metrics and correspondence indices refer to original, not downsampled clouds.
    evaluation = reg.evaluate_registration(source, target, distance, result.transformation)
    return result.transformation, aligned, evaluation


class SvO3PointCloudGlobalRegistrationNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Estimate a rigid alignment without an initial transformation."""
    bl_idname = 'SvO3PointCloudGlobalRegistrationNode'
    bl_label = 'Point Cloud Global Registration'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    method: EnumProperty(items=[
        ('RANSAC','RANSAC','Robust feature matching'),
        ('FGR','Fast Global Registration','Optimized feature matching'),
    ], default='RANSAC', update=updateNode)
    voxel_size: FloatProperty(name='Voxel Size', default=0.1, min=1e-8, update=updateNode)
    distance_factor: FloatProperty(name='Distance Factor', default=1.5, min=1e-8, update=updateNode)
    iterations: IntProperty(name='RANSAC Iterations', default=100000, min=1, update=updateNode)
    fgr_iterations: IntProperty(name='FGR Iterations', default=64, min=1, update=updateNode)
    confidence: FloatProperty(name='Confidence', default=0.999, min=0.001, max=1, update=updateNode)
    mutual: BoolProperty(name='Mutual Filter', default=True, update=updateNode)

    def sv_init(self, context):
        for name in ('Source','Target'):
            self.inputs.new('SvO3PointCloudSocket',name).is_mandatory = True
        for name, prop in [('Voxel Size','voxel_size'),('Distance Factor','distance_factor')]:
            s = self.inputs.new('SvStringsSocket',name)
            s.prop_name = prop
            s.nesting_level = 1
            s.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvMatrixSocket','Matrix')
        self.outputs.new('SvO3PointCloudSocket','Aligned Source')
        for name in ('Fitness','Inlier RMSE','Correspondences'):
            self.outputs.new('SvStringsSocket',name)

    def draw_buttons(self, context, layout):
        layout.prop(self,'method',text='')
        if self.method == 'RANSAC':
            layout.prop(self,'iterations')
            layout.prop(self,'confidence')
            layout.prop(self,'mutual')
        else:
            layout.prop(self,'fgr_iterations')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(5)]
        for source,target,voxel,factor in zip(*params):
            iterations = self.iterations if self.method == 'RANSAC' else self.fgr_iterations
            matrix,aligned,metrics = global_register(source,target,float(voxel),float(factor),
                self.method,iterations,self.confidence,self.mutual)
            row = [Matrix(matrix.tolist()), aligned, metrics.fitness, metrics.inlier_rmse,
                   np.asarray(metrics.correspondence_set).tolist()]
            for output,value in zip(outputs,row):
                output.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudGlobalRegistrationNode,))
