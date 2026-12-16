import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_tangent import tangent_tensor

class SvO3TriangleMeshTangentSpaceNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Native MikkTSpace tangent vectors and handedness."""
    bl_idname = 'SvO3TriangleMeshTangentSpaceNode'
    bl_label = 'Triangle Mesh Tangent Space'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvVerticesSocket','Tangents')
        self.outputs.new('SvVerticesSocket','Bitangents')
        self.outputs.new('SvVerticesSocket','Normals')
        self.outputs.new('SvStringsSocket','Signs')

    def draw_buttons(self, context, layout):
        if o3d is not None and not hasattr(o3d.t.geometry.TriangleMesh,'compute_tangent_space'):
            layout.label(text='Requires native tangent API',icon='ERROR')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'list_match')
        layout.prop(self,'output_numpy')

    def process_data(self, params):
        result = [[],[],[],[]]
        for mesh in params[0]:
            tensor = tangent_tensor(mesh)
            tangents = tensor.vertex.tangents.numpy()
            normals = tensor.vertex.normals.numpy()
            if (tangents.shape != (len(mesh.vertices),4) or normals.shape != (len(mesh.vertices),3)
                    or not np.array_equal(tensor.triangle.indices.numpy(),np.asarray(mesh.triangles))
                    or not np.array_equal(tensor.vertex.positions.numpy(),np.asarray(mesh.vertices,dtype=np.float32))):
                raise RuntimeError('Native tangent calculation changed vertex mapping')
            vectors,signs = tangents[:,:3],tangents[:,3]
            bitangents = np.cross(normals,vectors)*signs[:,None]
            for out,array in zip(result,(vectors,bitangents,normals,signs)):
                if not np.isfinite(array).all():
                    raise RuntimeError('Native tangent calculation produced nonfinite data')
                out.append(array.copy() if self.output_numpy else array.tolist())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshTangentSpaceNode,))
