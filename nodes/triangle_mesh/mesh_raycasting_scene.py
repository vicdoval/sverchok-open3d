import bpy
from bpy.props import EnumProperty
from sverchok.data_structure import updateNode
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from .mesh_spatial_query import resolve_scene, make_combined_scene


class SvO3MeshRaycastingSceneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Build a reusable spatial acceleration structure from a triangle mesh."""
    bl_idname = 'SvO3MeshRaycastingSceneNode'
    bl_label = 'Triangle Mesh Raycasting Scene'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    mode: EnumProperty(name='Grouping', items=[
        ('INDIVIDUAL', 'Individual', 'One scene per mesh'),
        ('COMBINED', 'Combined', 'One scene per group of meshes'),
    ], default='INDIVIDUAL', update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvO3RaycastingSceneSocket', 'O3D Scene')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', expand=True)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        if self.mode == 'COMBINED':
            return [make_combined_scene(params[0])] if len(params[0]) else []
        scenes = {}
        return [resolve_scene(mesh, scenes) for mesh in params[0]]


register, unregister = bpy.utils.register_classes_factory((SvO3MeshRaycastingSceneNode,))
