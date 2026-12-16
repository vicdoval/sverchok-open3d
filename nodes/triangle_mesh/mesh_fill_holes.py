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

class SvO3MeshFillHolesNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Triangulate holes up to an approximate radius."""
    bl_idname = 'SvO3MeshFillHolesNode'
    bl_label = 'Triangle Mesh Fill Holes'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    radius: FloatProperty(name='Max Radius', default=1.0, min=0, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        scalar(self, 'Max Radius', 'radius')
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        result = []
        for mesh, radius in zip(*params):
            if not np.isfinite(radius) or radius < 0:
                raise ValueError('Max Radius must be finite and nonnegative')
            result.append(tensor_mesh(mesh).fill_holes(float(radius)).to_legacy())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3MeshFillHolesNode,))
