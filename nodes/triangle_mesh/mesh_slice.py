"""Parallel sections of an Open3D triangle mesh."""
import bpy
import numpy as np
from bpy.props import BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def slice_mesh(mesh, point, normal, offsets):
    """Return one independent line network per signed plane offset."""
    point = np.asarray(point, dtype=np.float64).reshape(3)
    normal = np.asarray(normal, dtype=np.float64).reshape(3)
    length = np.linalg.norm(normal)
    offsets = np.asarray(offsets, dtype=np.float64).reshape(-1)
    if not np.isfinite(point).all() or not np.isfinite(length) or length == 0:
        raise ValueError('Plane point and nonzero normal must be finite')
    if not np.isfinite(offsets).all():
        raise ValueError('Offsets must be finite')
    normal = normal / length
    if not len(mesh.triangles):
        return [(np.empty((0,3)), np.empty((0,2), dtype=np.int64)) for _ in offsets]
    tensor = o3d.t.geometry.TriangleMesh.from_legacy(mesh)
    p = o3d.core.Tensor(point.astype(np.float32))
    n = o3d.core.Tensor(normal.astype(np.float32))
    result = []
    # Separate calls retain the identity of empty, repeated and unordered sections.
    for offset in offsets:
        lines = tensor.slice_plane(p, n, [float(offset)])
        verts = lines.point.positions.numpy() if 'positions' in lines.point else np.empty((0,3))
        edges = lines.line.indices.numpy() if 'indices' in lines.line else np.empty((0,2), dtype=np.int64)
        result.append((verts.reshape(-1,3), edges.reshape(-1,2)))
    return result


class SvO3MeshSliceNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract parallel planar sections as Sverchok vertices and edges."""
    bl_idname = 'SvO3MeshSliceNode'
    bl_label = 'Mesh Slice Planes'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'Mesh').is_mandatory = True
        for name, value in [('Point',(0,0,0)), ('Normal',(0,0,1))]:
            socket = self.inputs.new('SvVerticesSocket', name)
            socket.use_prop = True
            socket.default_property = value
            socket.nesting_level = 2
            socket.pre_processing = 'ONE_ITEM'
        socket = self.inputs.new('SvStringsSocket', 'Offsets')
        socket.nesting_level = 2
        socket.use_prop = True
        socket.default_property = 0.0
        self.outputs.new('SvVerticesSocket', 'Vertices')
        self.outputs.new('SvStringsSocket', 'Edges')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        vertices, edges = [], []
        for mesh, point, normal, offsets in zip(*params):
            sections = slice_mesh(mesh, point, normal, offsets)
            vertices.append([v if self.output_numpy else v.tolist() for v, e in sections])
            edges.append([e if self.output_numpy else e.tolist() for v, e in sections])
        return vertices, edges


register, unregister = bpy.utils.register_classes_factory((SvO3MeshSliceNode,))
