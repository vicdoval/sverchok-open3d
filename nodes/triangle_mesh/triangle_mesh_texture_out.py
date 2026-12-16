import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_textures import (
    image_array, read_image, make_image, uv_tensor, attach_albedo, texture_size)


class SvO3TriangleMeshTextureOutNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract independent Legacy images, pixels and dimensions."""
    bl_idname = 'SvO3TriangleMeshTextureOutNode'
    bl_label = 'Triangle Mesh Texture Out'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for name in ('Images','Pixels','Width','Height','Channels'):
            self.outputs.new('SvStringsSocket', name)

    def process_data(self, params):
        result = [[],[],[],[],[]]
        linked = [socket.is_linked for socket in self.outputs]
        needed = linked if any(linked) else [True]*5
        for mesh in params[0]:
            row = [[],[],[],[],[]]
            for image in mesh.textures:
                array = image_array(image)
                if needed[0]:
                    row[0].append(make_image(array.copy()))
                if needed[1]:
                    row[1].append(array.copy())
                row[2].append(array.shape[1])
                row[3].append(array.shape[0])
                row[4].append(array.shape[2] if array.ndim == 3 else 1)
            for out, value in zip(result,row):
                out.append(value)
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshTextureOutNode,))
