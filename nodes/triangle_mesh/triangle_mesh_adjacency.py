import bpy
import numpy as np
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


class SvO3TriangleMeshAdjacencyNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """List the edge-connected neighbors of each vertex."""
    bl_idname = 'SvO3TriangleMeshAdjacencyNode'
    bl_label = 'Triangle Mesh Adjacency'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvStringsSocket', 'Vertex Neighbors')
        self.outputs.new('SvStringsSocket', 'Degree')

    def process_data(self, params):
        neighbors, degrees = [], []
        for mesh in params[0]:
            # Build a geometry-only snapshot to avoid mutating the input adjacency cache.
            snapshot = o3d.geometry.TriangleMesh(mesh.vertices, mesh.triangles)
            snapshot.compute_adjacency_list()
            row = [sorted(ids) for ids in snapshot.adjacency_list]
            neighbors.append(row)
            degrees.append([len(ids) for ids in row])
        return neighbors, degrees

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshAdjacencyNode,))
