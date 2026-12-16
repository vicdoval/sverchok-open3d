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

class SvO3MeshClipPlaneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Clip a mesh against a plane; the cut boundary is not capped."""
    bl_idname = 'SvO3MeshClipPlaneNode'
    bl_label = 'Triangle Mesh Clip Plane'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for name, value in [('Point', (0,0,0)), ('Normal', (0,0,1))]:
            socket = self.inputs.new('SvVerticesSocket', name)
            socket.use_prop = True
            socket.default_property = value
            socket.nesting_level = 2
            socket.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3TriangleMeshSocket', 'Positive')
        self.outputs.new('SvO3TriangleMeshSocket', 'Negative')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        positive, negative = [], []
        for mesh, point, normal in zip(*params):
            point = np.asarray(point, dtype=np.float32).reshape(3)
            normal = np.asarray(normal, dtype=np.float32).reshape(3)
            length = np.linalg.norm(normal)
            if not np.isfinite(point).all() or not np.isfinite(length) or length == 0:
                raise ValueError('Plane point and nonzero normal must be finite')
            normal = normal / length
            m = tensor_mesh(mesh)
            p, n = o3d.core.Tensor(point), o3d.core.Tensor(normal)
            positive.append(m.clip_plane(p, n).to_legacy())
            negative.append(m.clip_plane(p, -n).to_legacy())
        return positive, negative

register, unregister = bpy.utils.register_classes_factory((SvO3MeshClipPlaneNode,))
