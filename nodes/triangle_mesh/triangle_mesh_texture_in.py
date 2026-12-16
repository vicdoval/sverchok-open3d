import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_textures import (
    image_array, read_image, make_image, uv_tensor, attach_albedo, texture_size)
import copy


class SvO3TriangleMeshTextureInNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Replace the Legacy texture table with images or image file paths."""
    bl_idname = 'SvO3TriangleMeshTextureInNode'
    bl_label = 'Triangle Mesh Texture In'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        socket = self.inputs.new('SvStringsSocket', 'Images / Paths')
        socket.nesting_level = 2
        socket.is_mandatory = True
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def process_data(self, params):
        meshes = []
        for mesh, images in zip(*params):
            textures = [read_image(value) for value in images]
            result = copy.deepcopy(mesh)
            ids = np.asarray(mesh.triangle_material_ids)
            if textures:
                if not mesh.has_triangle_uvs():
                    raise ValueError('Texture In requires triangle UVs')
                if mesh.has_triangle_material_ids():
                    if np.any(ids < 0) or np.any(ids >= len(textures)):
                        raise ValueError('Material IDs must index the replacement texture table')
                else:
                    if len(textures) != 1:
                        raise ValueError('Multiple textures require triangle material IDs')
                    result.triangle_material_ids = o3d.utility.IntVector(
                        np.zeros(len(mesh.triangles), dtype=np.int32))
            result.textures = textures
            meshes.append(result)
        return meshes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshTextureInNode,))
