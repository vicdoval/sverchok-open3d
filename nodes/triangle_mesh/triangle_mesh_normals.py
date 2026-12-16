import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
import copy


class SvO3TriangleMeshNormalsNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Calculate or normalize normals on an independent Legacy mesh."""
    bl_idname = 'SvO3TriangleMeshNormalsNode'
    bl_label = 'Triangle Mesh Normals'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    mode: EnumProperty(items=[('BOTH','Vertex & Face',''),('VERTEX','Vertex',''),
                              ('FACE','Face',''),('NORMALIZE','Normalize Existing','')],
                       default='BOTH', update=updateNode)
    normalized: BoolProperty(name='Normalized', default=True, update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvVerticesSocket', 'Vertex Normals')
        self.outputs.new('SvVerticesSocket', 'Face Normals')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')
        if self.mode != 'NORMALIZE':
            layout.prop(self, 'normalized')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        layout.prop(self, 'output_numpy')

    def process_data(self, params):
        meshes, vertices, faces = [], [], []
        for source in params[0]:
            mesh = copy.deepcopy(source)
            if self.mode == 'NORMALIZE':
                mesh.normalize_normals()
            elif len(mesh.triangles):
                if self.mode == 'FACE':
                    mesh.compute_triangle_normals(self.normalized)
                else:
                    mesh.compute_vertex_normals(self.normalized)
                    if self.mode == 'VERTEX':
                        mesh.triangle_normals = o3d.utility.Vector3dVector(
                            np.asarray(source.triangle_normals))
            meshes.append(mesh)
            vn, fn = np.asarray(mesh.vertex_normals), np.asarray(mesh.triangle_normals)
            vertices.append(vn.copy() if self.output_numpy else vn.tolist())
            faces.append(fn.copy() if self.output_numpy else fn.tolist())
        return meshes, vertices, faces

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshNormalsNode,))
