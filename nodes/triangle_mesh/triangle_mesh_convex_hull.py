import bpy
import numpy as np
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


class SvO3TriangleMeshConvexHullNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Convex envelope and source vertex indices."""
    bl_idname = 'SvO3TriangleMeshConvexHullNode'
    bl_label = 'Triangle Mesh Convex Hull'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvO3TriangleMeshSocket', 'Hull')
        self.outputs.new('SvStringsSocket', 'Vertex Indices')

    def process_data(self, params):
        hulls, indices = [], []
        for mesh in params[0]:
            vertices = np.asarray(mesh.vertices)
            if len(vertices) < 4 or not np.isfinite(vertices).all():
                raise ValueError('Convex hull requires at least four finite vertices')
            if np.linalg.matrix_rank(vertices - vertices[0]) < 3:
                raise ValueError('Convex hull requires noncoplanar vertices')
            hull, ids = mesh.compute_convex_hull()
            if mesh.has_vertex_colors():
                hull.vertex_colors = o3d.utility.Vector3dVector(
                    np.asarray(mesh.vertex_colors)[np.asarray(ids)])
            hulls.append(hull)
            indices.append(list(ids))
        return hulls, indices

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshConvexHullNode,))
