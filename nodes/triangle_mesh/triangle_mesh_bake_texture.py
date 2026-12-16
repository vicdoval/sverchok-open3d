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


class SvO3TriangleMeshBakeTextureNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Bake native or socket-provided float attributes in UV space."""
    bl_idname = 'SvO3TriangleMeshBakeTextureNode'
    bl_label = 'Triangle Mesh Bake Texture'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    domain: EnumProperty(items=[('VERTEX','Vertex',''),('FACE','Face','')],
                         default='VERTEX', update=updateNode)
    source: EnumProperty(items=[('COLOR','Vertex Color',''),('POSITION','Position / Center',''),
                               ('NORMAL','Normal',''),('DATA','Custom Data','')],
                         default='COLOR', update=updateNode)
    size: IntProperty(name='Size', default=512, min=1, max=4096, update=updateNode)
    margin: FloatProperty(name='Margin', default=2, min=0, update=updateNode)
    fill: FloatProperty(name='Fill', default=0, update=updateNode)
    attach: BoolProperty(name='Set Albedo', description='Replace the texture table with the baked color and assign all faces to material 0', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        socket = self.inputs.new('SvStringsSocket', 'Data')
        socket.nesting_level = 3
        for name, prop in [('Size','size'),('Margin','margin'),('Fill','fill')]:
            scalar(self, name, prop)
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvStringsSocket', 'Image')
        self.outputs.new('SvStringsSocket', 'Pixels')

    def pre_setup(self):
        # Scalar data must be expressed as one-component vectors, e.g. [[1],[2]].
        self.inputs['Data'].hide_safe = self.source != 'DATA'

    def draw_buttons(self, context, layout):
        layout.prop(self, 'domain', text='')
        layout.prop(self, 'source', text='')
        if self.source == 'COLOR' and self.domain == 'VERTEX':
            layout.prop(self, 'attach')

    def process_data(self, params):
        meshes, images, pixels = [], [], []
        for mesh, data, size, margin, fill in zip(*params):
            size = texture_size(size)
            if not np.isfinite([margin,fill]).all() or margin < 0:
                raise ValueError('Margin must be nonnegative and fill finite')
            tensor = uv_tensor(mesh)
            vertices = np.asarray(mesh.vertices)
            faces = np.asarray(mesh.triangles)
            vertex = self.domain == 'VERTEX'
            color = self.source == 'COLOR'
            if color:
                if not vertex or not mesh.has_vertex_colors():
                    raise ValueError('Vertex Color requires vertex domain and existing colors')
                values = np.asarray(mesh.vertex_colors)
            elif self.source == 'POSITION':
                values = vertices if vertex else vertices[faces].mean(axis=1)
            elif self.source == 'NORMAL':
                import copy
                normal_mesh = copy.deepcopy(mesh)
                if vertex and not mesh.has_vertex_normals():
                    normal_mesh.compute_vertex_normals()
                elif not vertex and not mesh.has_triangle_normals():
                    normal_mesh.compute_triangle_normals()
                values = np.asarray(normal_mesh.vertex_normals if vertex else normal_mesh.triangle_normals)
            else:
                values = np.asarray(data)
            values = np.asarray(values, dtype=np.float32)
            if values.ndim == 1:
                values = values[:,None]
            if (values.ndim != 2 or values.shape[0] != (len(vertices) if vertex else len(faces))
                    or values.shape[1] not in (1,3) or not np.isfinite(values).all()):
                raise ValueError('Data must provide one or three finite components per vertex or face')
            target = tensor.vertex if vertex else tensor.triangle
            target['bake_data'] = o3d.core.Tensor(values)
            method = tensor.bake_vertex_attr_textures if vertex else tensor.bake_triangle_attr_textures
            array = method(size, {'bake_data'}, float(margin), float(fill), False)['bake_data'].numpy().copy()
            if color:
                image = make_image(np.rint(np.clip(array,0,1)*255).astype(np.uint8))
            else:
                image = make_image(array.astype(np.float32))
            meshes.append(attach_albedo(mesh,image) if self.attach and color else mesh)
            images.append(image)
            pixels.append(array)
        return meshes, images, pixels

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshBakeTextureNode,))
