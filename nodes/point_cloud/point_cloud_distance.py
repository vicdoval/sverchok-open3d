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

class SvO3PointCloudDistanceNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Nearest target point distance for every source point."""
    bl_idname = 'SvO3PointCloudDistanceNode'
    bl_label = 'Point Cloud Distance'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'Source').is_mandatory = True
        self.inputs.new('SvO3PointCloudSocket', 'Target').is_mandatory = True
        self.outputs.new('SvStringsSocket', 'Distance')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        result = []
        for source, target in zip(*params):
            if len(source.points) and not len(target.points):
                raise ValueError('Target cloud must not be empty')
            values = np.asarray(source.compute_point_cloud_distance(target)) if len(source.points) else np.empty(0)
            result.append(values if self.output_numpy else values.tolist())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudDistanceNode,))
