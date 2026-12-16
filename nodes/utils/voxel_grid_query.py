import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


class SvO3VoxelGridQueryNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Test whether each query point lies in an occupied cell."""
    bl_idname = 'SvO3VoxelGridQueryNode'
    bl_label = 'Voxel Grid Query'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3VoxelGridSocket','O3D Grid').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Points').is_mandatory = True
        self.outputs.new('SvStringsSocket','Occupied')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self, params):
        result = []
        for grid,points in zip(*params):
            points = np.asarray(points,dtype=np.float64).reshape(-1,3)
            if not np.isfinite(points).all():
                raise ValueError('Query points must be finite')
            values = np.asarray(grid.check_if_included(o3d.utility.Vector3dVector(points)),dtype=bool) if len(points) else np.empty(0,dtype=bool)
            result.append(values if self.output_numpy else values.tolist())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridQueryNode,))
