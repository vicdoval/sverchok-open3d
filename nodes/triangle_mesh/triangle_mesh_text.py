import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshTextNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Generate triangulated text using the Open3D built-in font."""
    bl_idname = 'SvO3TriangleMeshTextNode'
    bl_label = 'Triangle Mesh Text'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    text: StringProperty(name='Text', default='Open3D', update=updateNode)
    depth: FloatProperty(name='Depth', default=0.0, min=0, update=updateNode)

    def sv_init(self, context):
        scalar(self, 'Text', 'text')
        scalar(self, 'Depth', 'depth')
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def process_data(self, params):
        meshes = []
        for text, depth in zip(*params):
            if not isinstance(text, str):
                raise ValueError('Text must be a string')
            if not np.isfinite(depth) or depth < 0:
                raise ValueError('Depth must be finite and nonnegative')
            if not text.strip():
                meshes.append(o3d.geometry.TriangleMesh())
                continue
            if not text.isascii():
                raise ValueError('Open3D text supports ASCII only')
            meshes.append(o3d.t.geometry.TriangleMesh.create_text(text, float(depth)).to_legacy())
        return meshes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshTextNode,))
