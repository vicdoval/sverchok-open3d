import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3PointCloudFarthestSamplingNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Greedy farthest point sampling for spatially distributed subsets."""
    bl_idname = 'SvO3PointCloudFarthestSamplingNode'
    bl_label = 'Point Cloud Farthest Sampling'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    count: IntProperty(name='Count', default=100, min=0, update=updateNode)
    start_index: IntProperty(name='Start Index', default=0, min=0, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        scalar(self, 'Count', 'count')
        scalar(self, 'Start Index', 'start_index')
        self.outputs.new('SvO3PointCloudSocket', 'O3D Point Cloud')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        result = []
        for cloud, count, start in zip(*params):
            size = len(cloud.points)
            count, start = int(count), int(start)
            if count < 0:
                raise ValueError('Count must be nonnegative')
            if count == 0 or size == 0:
                result.append(o3d.geometry.PointCloud())
            elif count >= size:
                result.append(o3d.geometry.PointCloud(cloud))
            else:
                if not 0 <= start < size:
                    raise ValueError('Start Index out of range')
                result.append(cloud.farthest_point_down_sample(count, start))
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudFarthestSamplingNode,))
