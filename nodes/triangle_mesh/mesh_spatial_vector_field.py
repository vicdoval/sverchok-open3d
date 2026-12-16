import bpy
from bpy.props import EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from .mesh_spatial_query import resolve_scene, update_geometry_input
from sverchok_open3d.utils.spatial_fields import O3DScalarField, O3DClosestVectorField


class SvO3MeshVectorFieldNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Closest-surface displacement, position or normal vector field."""
    bl_idname = 'SvO3MeshVectorFieldNode'
    bl_label = 'Triangle Mesh Spatial Vector Field'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry', items=[
        ('MESH', 'Mesh', 'Build a scene from a mesh'),
        ('SCENE', 'Scene', 'Reuse a prebuilt scene'),
    ], default='MESH', update=update_geometry_input)
    batch_size: IntProperty(name='Batch Size', default=262144, min=1, update=updateNode)

    mode: EnumProperty(items=[
        ('DISPLACEMENT', 'Attraction', 'Vector from query to closest surface'),
        ('POSITION', 'Closest Position', 'Absolute surface coordinates'),
        ('NORMAL', 'Face Normal', 'Closest triangle normal'),
    ], default='DISPLACEMENT', update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvVectorFieldSocket', 'Field')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'geometry_mode', expand=True)
        layout.prop(self, 'mode')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'batch_size')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        scenes = {}
        return [O3DClosestVectorField(resolve_scene(mesh, scenes), self.mode, self.batch_size)
                for mesh in params[0]]

register, unregister = bpy.utils.register_classes_factory((SvO3MeshVectorFieldNode,))
