import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_textures import (
    image_array, read_image, make_image, uv_tensor, attach_albedo, texture_size)

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshAmbientOcclusionNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Bake a grayscale ambient occlusion image (Open3D 0.20+)."""
    bl_idname = 'SvO3TriangleMeshAmbientOcclusionNode'
    bl_label = 'Triangle Mesh Ambient Occlusion'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    size: IntProperty(name='Size', default=256, min=1, max=4096, update=updateNode)
    rays: IntProperty(name='Rays', default=32, min=1, update=updateNode)
    distance: FloatProperty(name='Max Distance', default=0, min=0, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for name, prop in [('Size','size'),('Rays','rays'),('Max Distance','distance')]:
            scalar(self,name,prop)
        self.outputs.new('SvStringsSocket', 'Image')
        self.outputs.new('SvStringsSocket', 'Pixels')

    def draw_buttons(self, context, layout):
        if o3d is not None and not hasattr(o3d.t.geometry.TriangleMesh,'compute_ambient_occlusion'):
            layout.label(text='Requires Open3D 0.20', icon='ERROR')

    def process_data(self, params):
        if not hasattr(o3d.t.geometry.TriangleMesh,'compute_ambient_occlusion'):
            raise RuntimeError('Ambient Occlusion requires Open3D 0.20 or newer')
        images,pixels = [],[]
        for mesh,size,rays,distance in zip(*params):
            size = texture_size(size)
            if (not np.isfinite([rays,distance]).all() or int(rays)!=rays
                    or rays < 1 or distance < 0 or size*size*rays > 268435456):
                raise ValueError('Invalid ray parameters or excessive AO ray count')
            tensor = uv_tensor(mesh)
            tensor.compute_vertex_normals()
            image = tensor.compute_ambient_occlusion(
                size,int(rays),float(distance) if distance else float('inf'),False).to_legacy()
            images.append(image)
            pixels.append(np.asarray(image).copy())
        return images,pixels

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshAmbientOcclusionNode,))
