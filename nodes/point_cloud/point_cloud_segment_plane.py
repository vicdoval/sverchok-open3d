import bpy
import numpy as np
from bpy.props import FloatProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

def scalar_socket(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'

class SvO3PointCloudSegmentPlaneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Fit a dominant plane with RANSAC and split its inliers."""
    bl_idname = 'SvO3PointCloudSegmentPlaneNode'
    bl_label = 'Point Cloud Segment Plane'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    threshold: FloatProperty(name='Threshold', default=0.01, min=0.000001, update=updateNode)
    iterations: IntProperty(name='Iterations', default=1000, min=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        scalar_socket(self, 'Threshold', 'threshold')
        scalar_socket(self, 'Iterations', 'iterations')
        self.outputs.new('SvStringsSocket', 'Plane')
        self.outputs.new('SvStringsSocket', 'Indices')
        self.outputs.new('SvO3PointCloudSocket', 'Inliers')
        self.outputs.new('SvO3PointCloudSocket', 'Outliers')

    def process_data(self, params):
        models, indices, inliers, outliers = [], [], [], []
        for cloud, threshold, iterations in zip(*params):
            if threshold <= 0 or int(iterations) < 1:
                raise ValueError('Threshold and Iterations must be positive')
            if len(cloud.points) < 3:
                raise ValueError('Plane fitting requires at least three points')
            model, ids = cloud.segment_plane(float(threshold), 3, int(iterations))
            models.append(list(model))
            indices.append(list(ids))
            inliers.append(cloud.select_by_index(ids))
            outliers.append(cloud.select_by_index(ids, invert=True))
        return models, indices, inliers, outliers

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudSegmentPlaneNode,))
