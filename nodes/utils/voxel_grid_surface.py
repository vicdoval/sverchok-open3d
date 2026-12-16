import bpy
from bpy.props import EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.utils.voxel_grid import grid_surface, grid_surface_greedy


class SvO3VoxelGridSurfaceNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract exposed voxel faces as a welded quad mesh."""
    bl_idname = 'SvO3VoxelGridSurfaceNode'
    bl_label = 'Voxel Grid Surface'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    method: EnumProperty(name='Method',items=[
        ('CELLS','Cell Faces','One quad per exposed voxel face'),
        ('GREEDY','Greedy','Merge coplanar rectangles; may introduce T-junctions')],
        default='CELLS',update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3VoxelGridSocket','O3D Grid').is_mandatory = True
        self.outputs.new('SvVerticesSocket','Vertices')
        self.outputs.new('SvStringsSocket','Faces')

    def draw_buttons(self, context, layout):
        layout.prop(self,'method',expand=True)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self, params):
        vertices, faces = [], []
        for grid in params[0]:
            v,f = (grid_surface_greedy if self.method == 'GREEDY' else grid_surface)(grid)
            vertices.append(v if self.output_numpy else v.tolist())
            faces.append(f if self.output_numpy else f.tolist())
        return vertices,faces

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridSurfaceNode,))
