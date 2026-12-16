import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_tangent import tangent_tensor
from sverchok_open3d.utils.mesh_textures import read_image, image_array

class SvO3TriangleMeshNormalMapTransformNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Convert a normal map between tangent and world coordinates."""
    bl_idname = 'SvO3TriangleMeshNormalMapTransformNode'
    bl_label = 'Triangle Mesh Normal Map Transform'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    direction: EnumProperty(items=[('TANGENT','World to Tangent',''),('WORLD','Tangent to World','')],
                            default='TANGENT',update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh').is_mandatory = True
        socket = self.inputs.new('SvStringsSocket','Image / Path')
        socket.nesting_level = 1
        socket.pre_processing = 'ONE_ITEM'
        socket.is_mandatory = True
        self.outputs.new('SvStringsSocket','Image')
        self.outputs.new('SvStringsSocket','Pixels')

    def draw_buttons(self, context, layout):
        layout.prop(self,'direction',text='')
        if o3d is not None and not hasattr(o3d.t.geometry.TriangleMesh,'transform_normal_map'):
            layout.label(text='Requires native normal map API',icon='ERROR')

    def process_data(self, params):
        if not hasattr(o3d.t.geometry.TriangleMesh,'transform_normal_map'):
            raise RuntimeError('Normal Map Transform requires an Open3D build with transform_normal_map (0.20+)')
        images,pixels = [],[]
        for mesh,value in zip(*params):
            array = image_array(read_image(value))
            if array.ndim != 3 or array.shape[2] != 3 or array.shape[0] != array.shape[1]:
                raise ValueError('Normal map must be a square RGB image')
            if array.dtype not in (np.uint8,np.float32) or (array.dtype == np.float32 and np.any(np.abs(array)>1)):
                raise ValueError('Normal map must be UInt8 RGB or Float32 RGB in [-1,1]')
            if array.shape[0]>4096:
                raise ValueError('Normal map size exceeds 4096')
            tensor = tangent_tensor(mesh)
            result = tensor.transform_normal_map(
                o3d.t.geometry.Image(o3d.core.Tensor(array)),self.direction=='TANGENT',False).to_legacy()
            images.append(result)
            pixels.append(np.asarray(result).copy())
        return images,pixels

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshNormalMapTransformNode,))
