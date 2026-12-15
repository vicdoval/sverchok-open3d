import bpy
from bpy.props import FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.utils.plane_segmentation import extract_planes, integer


def scalar_socket(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3PointCloudSegmentPlaneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract one or more dominant planes using reproducible RANSAC."""
    bl_idname = 'SvO3PointCloudSegmentPlaneNode'
    bl_label = 'Point Cloud Segment Plane'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    threshold: FloatProperty(name='Threshold', default=0.01, min=0.000001,
        description='Maximum orthogonal distance to a plane in scene units', update=updateNode)
    iterations: IntProperty(name='Iterations', default=1000, min=1,
        description='RANSAC hypotheses per extracted plane', update=updateNode)
    seed: IntProperty(name='Seed', default=0, min=0,
        description='Local random seed; identical inputs reproduce the same hypotheses', update=updateNode)
    max_planes: IntProperty(name='Max Planes', default=1, min=1,
        description='Maximum planes per input cloud; 1 retains the original output nesting', update=updateNode)
    min_points: IntProperty(name='Min Points', default=3, min=3,
        description='Minimum accepted inliers per plane; increase to ignore small accidental planes', update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        scalar_socket(self, 'Threshold', 'threshold')
        scalar_socket(self, 'Iterations', 'iterations')
        scalar_socket(self, 'Seed', 'seed')
        scalar_socket(self, 'Max Planes', 'max_planes')
        scalar_socket(self, 'Min Points', 'min_points')
        self.outputs.new('SvStringsSocket', 'Plane')
        self.outputs.new('SvStringsSocket', 'Indices')
        self.outputs.new('SvO3PointCloudSocket', 'Inliers')
        self.outputs.new('SvO3PointCloudSocket', 'Outliers')

    def process_data(self, params):
        models, indices, inliers, outliers = [], [], [], []
        for cloud, threshold, iterations, seed, max_planes, min_points in zip(*params):
            limit = integer(max_planes,'Max Planes',1)
            planes, ids, segments, residual = extract_planes(
                cloud,threshold,iterations,seed,limit,min_points)
            if limit == 1:
                # Keep the original one-plane socket structure (including a
                # corresponding empty cloud if there is no valid plane).
                models.append(planes[0] if planes else [])
                indices.append(ids[0] if ids else [])
                inliers.append(segments[0] if segments else cloud.select_by_index([]))
            else:
                models.append(planes)
                indices.append(ids)
                inliers.append(segments)
            outliers.append(residual)
        return models, indices, inliers, outliers


register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudSegmentPlaneNode,))
