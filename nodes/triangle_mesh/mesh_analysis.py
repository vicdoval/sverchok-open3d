import bpy
import numpy as np
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode


class SvO3MeshAnalysisNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Measure surface geometry and check triangle mesh topology."""
    bl_idname = 'SvO3MeshAnalysisNode'
    bl_label = 'Triangle Mesh Analysis'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    names = ('Area', 'Volume', 'Watertight', 'Edge Manifold',
             'Vertex Manifold', 'Orientable', 'Self Intersecting',
             'Boundary Edges', 'Non-Manifold Edges', 'Euler Characteristic',
             'Non-Manifold Vertices', 'Boundary Vertex Mask', 'Non-Manifold Vertex Mask',
             'Intersecting Face Pairs', 'Intersecting Face Mask')

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for name in self.names:
            self.outputs.new('SvStringsSocket', name)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in self.names]
        # Direct algorithm tests may call this without connected sockets.
        linked = [socket.is_linked for socket in self.outputs]
        needed = linked if any(linked) else [True] * len(self.names)
        for mesh in params[0]:
            row = [None] * len(self.names)
            if needed[0]:
                row[0] = mesh.get_surface_area()
            if needed[1] or needed[2]:
                closed = bool(len(mesh.triangles)) and mesh.is_watertight()
                row[2] = closed
                if needed[1]:
                    row[1] = mesh.get_volume() if closed and mesh.is_orientable() else float('nan')
            if needed[3]:
                row[3] = mesh.is_edge_manifold(allow_boundary_edges=True)
            if needed[4]:
                row[4] = mesh.is_vertex_manifold()
            if needed[5]:
                row[5] = mesh.is_orientable()
            if needed[6]:
                row[6] = mesh.is_self_intersecting()
            if any(needed[i] for i in (7,8,9,11)):
                triangles = np.asarray(mesh.triangles)
                edges = np.concatenate((triangles[:, [0,1]], triangles[:, [1,2]], triangles[:, [2,0]]))
                edges.sort(axis=1)
                unique, counts = np.unique(edges, axis=0, return_counts=True)
                row[7] = unique[counts == 1].tolist()
                row[8] = unique[counts > 2].tolist()
                row[9] = len(mesh.vertices) - len(unique) + len(triangles)
                if needed[11]:
                    mask = np.zeros(len(mesh.vertices),dtype=bool)
                    mask[unique[counts == 1].ravel()] = True
                    row[11] = mask.tolist()
            if needed[10] or needed[12]:
                ids = np.asarray(mesh.get_non_manifold_vertices(),dtype=np.int64)
                row[10] = ids.tolist()
                mask = np.zeros(len(mesh.vertices),dtype=bool)
                mask[ids] = True
                row[12] = mask.tolist()
            if needed[13] or needed[14]:
                pairs = np.asarray(mesh.get_self_intersecting_triangles(),dtype=np.int64).reshape(-1,2)
                row[13] = pairs.tolist()
                mask = np.zeros(len(mesh.triangles),dtype=bool)
                mask[pairs.ravel()] = True
                row[14] = mask.tolist()
            for out, value in zip(outputs, row):
                out.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3MeshAnalysisNode,))
