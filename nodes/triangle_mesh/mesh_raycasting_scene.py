import bpy
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from .mesh_spatial_query import resolve_scene


class SvO3MeshRaycastingSceneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Build a reusable spatial acceleration structure from a triangle mesh."""
    bl_idname = 'SvO3MeshRaycastingSceneNode'
    bl_label = 'Mesh Raycasting Scene'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'Mesh').is_mandatory = True
        self.outputs.new('SvO3RaycastingSceneSocket', 'Scene')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        scenes = {}
        return [resolve_scene(mesh, scenes) for mesh in params[0]]


register, unregister = bpy.utils.register_classes_factory((SvO3MeshRaycastingSceneNode,))
