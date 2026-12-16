import bpy
import numpy as np
from mathutils import Matrix
from bpy.props import EnumProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def registration_inputs(node):
    for name in ('Source', 'Target'):
        node.inputs.new('SvO3PointCloudSocket', name).is_mandatory = True
    matrix = node.inputs.new('SvMatrixSocket', 'Initial Matrix')
    matrix.nesting_level = 1
    matrix.default_mode = 'MATRIX'
    scalar(node, 'Max Distance', 'max_distance')


def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


def validate(source, target, matrix, distance):
    if not len(source.points) or not len(target.points):
        raise ValueError('Registration requires nonempty source and target clouds')
    if not np.isfinite(distance) or distance <= 0:
        raise ValueError('Max Distance must be finite and positive')
    matrix = np.asarray(matrix, dtype=np.float64)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise ValueError('Initial Matrix must be a finite 4x4 transformation')
    if not np.allclose(matrix[3], [0, 0, 0, 1]):
        raise ValueError('Initial Matrix must be affine')
    return matrix


def metrics_outputs(node):
    for name in ('Fitness', 'Inlier RMSE', 'Correspondences'):
        node.outputs.new('SvStringsSocket', name)


def metrics(result):
    return [result.fitness, result.inlier_rmse, np.asarray(result.correspondence_set).tolist()]

class SvO3PointCloudICPNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Refine a source-to-target point cloud transformation with ICP."""
    bl_idname = 'SvO3PointCloudICPNode'
    bl_label = 'Point Cloud ICP'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    method: EnumProperty(items=[
        ('POINT', 'Point to Point', ''),
        ('PLANE', 'Point to Plane', 'Requires target normals'),
    ], default='POINT', update=updateNode)
    max_distance: FloatProperty(name='Max Distance', default=0.1, min=1e-8, update=updateNode)
    iterations: IntProperty(name='Iterations', default=30, min=1, update=updateNode)

    def sv_init(self, context):
        registration_inputs(self)
        scalar(self, 'Iterations', 'iterations')
        self.outputs.new('SvMatrixSocket', 'Matrix')
        self.outputs.new('SvO3PointCloudSocket', 'Aligned Source')
        metrics_outputs(self)

    def draw_buttons(self, context, layout):
        layout.prop(self, 'method', text='')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(5)]
        reg = o3d.pipelines.registration
        for source, target, matrix, distance, iterations in zip(*params):
            matrix = validate(source, target, matrix, distance)
            if int(iterations) < 1:
                raise ValueError('Iterations must be positive')
            if self.method == 'PLANE':
                if not target.has_normals():
                    raise ValueError('Point to Plane requires target normals')
                estimator = reg.TransformationEstimationPointToPlane()
            else:
                estimator = reg.TransformationEstimationPointToPoint(False)
            result = reg.registration_icp(source, target, float(distance), matrix, estimator,
                reg.ICPConvergenceCriteria(max_iteration=int(iterations)))
            aligned = o3d.geometry.PointCloud(source)
            aligned.transform(result.transformation)
            row = [Matrix(result.transformation.tolist()), aligned, *metrics(result)]
            for output, value in zip(outputs, row):
                output.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudICPNode,))
