import bpy
from bpy.props import EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from .mesh_spatial_query import resolve_scene, update_geometry_input
from sverchok_open3d.utils.spatial_fields import O3DScalarField, O3DClosestVectorField


class SvO3MeshScalarFieldNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Distance, signed distance and occupancy as lazy Sverchok scalar fields."""
    bl_idname = 'SvO3MeshScalarFieldNode'
    bl_label = 'Triangle Mesh Spatial Scalar Field'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry', items=[
        ('MESH', 'Mesh', 'Build a scene from a mesh'),
        ('SCENE', 'Scene', 'Reuse a prebuilt scene'),
    ], default='MESH', update=update_geometry_input)
    batch_size: IntProperty(name='Batch Size', default=262144, min=1, update=updateNode)

    mode: EnumProperty(items=[
        ('DISTANCE', 'Distance', ''), ('SIGNED', 'Signed Distance', ''),
        ('OCCUPANCY', 'Occupancy', ''),
    ], default='SIGNED', update=updateNode)
    samples: IntProperty(name='Ray Samples', default=1, min=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvScalarFieldSocket', 'Field')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'geometry_mode', expand=True)
        layout.prop(self, 'mode')
        if self.mode != 'DISTANCE':
            layout.prop(self, 'samples')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'batch_size')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        scenes = {}
        # Open3D requires a positive odd number of rays.
        samples = self.samples if self.samples % 2 else self.samples + 1
        return [O3DScalarField(resolve_scene(mesh, scenes), self.mode, samples, self.batch_size)
                for mesh in params[0]]

register, unregister = bpy.utils.register_classes_factory((SvO3MeshScalarFieldNode,))
