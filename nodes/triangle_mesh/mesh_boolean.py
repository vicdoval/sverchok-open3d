import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d

def tensor_mesh(mesh):
    if not len(mesh.triangles):
        raise ValueError('Operation requires a nonempty triangle mesh')
    return o3d.t.geometry.TriangleMesh.from_legacy(mesh)

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'

class SvO3MeshBooleanNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Boolean operation on two closed manifold triangle meshes."""
    bl_idname = 'SvO3MeshBooleanNode'
    bl_label = 'Triangle Mesh Boolean'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    operation: EnumProperty(items=[
        ('UNION', 'Union', ''), ('INTERSECTION', 'Intersection', ''),
        ('DIFFERENCE', 'Difference A - B', '')], default='UNION', update=updateNode)
    tolerance: FloatProperty(name='Tolerance', default=1e-6, min=0, precision=6, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh A').is_mandatory = True
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh B').is_mandatory = True
        scalar(self, 'Tolerance', 'tolerance')
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'operation', text='')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        result = []
        method = {'UNION':'boolean_union', 'INTERSECTION':'boolean_intersection',
                  'DIFFERENCE':'boolean_difference'}[self.operation]
        for a, b, tol in zip(*params):
            if not np.isfinite(tol) or tol < 0:
                raise ValueError('Tolerance must be finite and nonnegative')
            if not a.is_watertight() or not b.is_watertight():
                raise ValueError('Boolean requires watertight input meshes')
            result.append(getattr(tensor_mesh(a), method)(tensor_mesh(b), float(tol)).to_legacy())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3MeshBooleanNode,))
