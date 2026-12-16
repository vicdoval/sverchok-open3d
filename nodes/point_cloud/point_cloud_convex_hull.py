import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3PointCloudConvexHullNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Convex hull of a three-dimensional point cloud."""
    bl_idname = 'SvO3PointCloudConvexHullNode'
    bl_label = 'Point Cloud Convex Hull'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    joggle: BoolProperty(name='Joggle Input', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        self.outputs.new('SvO3TriangleMeshSocket', 'Hull')
        self.outputs.new('SvStringsSocket', 'Point Indices')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'joggle')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        meshes, indices = [], []
        for cloud in params[0]:
            if len(cloud.points) < 4:
                raise ValueError('A 3D convex hull requires at least four points')
            mesh, ids = cloud.compute_convex_hull(joggle_inputs=self.joggle)
            meshes.append(mesh)
            indices.append(list(ids))
        return meshes, indices

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudConvexHullNode,))
