import bpy
from bpy.props import EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.utils.voxel_grid import grid_boolean, grid_surface


class SvO3VoxelGridBooleanNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Boolean set operations on aligned sparse voxel grids."""
    bl_idname = 'SvO3VoxelGridBooleanNode'
    bl_label = 'Voxel Grid Boolean'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    operation: EnumProperty(items=[('UNION','Union',''),('INTERSECTION','Intersection',''),
        ('DIFFERENCE','Difference A - B',''),('XOR','Symmetric Difference','')],
        default='UNION',update=updateNode)

    def sv_init(self, context):
        for name in ('Grid A','Grid B'):
            self.inputs.new('SvO3VoxelGridSocket',name).is_mandatory = True
        self.outputs.new('SvO3VoxelGridSocket','O3D Grid')

    def draw_buttons(self, context, layout):
        layout.prop(self,'operation',text='')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'list_match')

    def process_data(self, params):
        return [grid_boolean(a,b,self.operation) for a,b in zip(*params)]

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridBooleanNode,))
