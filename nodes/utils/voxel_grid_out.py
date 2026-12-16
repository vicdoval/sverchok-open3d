import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


class SvO3VoxelGridOutNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract occupied cell centers and integer indices."""
    bl_idname = 'SvO3VoxelGridOutNode'
    bl_label = 'Voxel Grid Out'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3VoxelGridSocket','O3D Grid').is_mandatory = True
        for kind,name in [('SvVerticesSocket','Centers'),('SvStringsSocket','Indices'),
                          ('SvColorSocket','Colors'),('SvVerticesSocket','Origin'),
                          ('SvStringsSocket','Voxel Size')]:
            self.outputs.new(kind,name)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(5)]
        for grid in params[0]:
            voxels = grid.get_voxels()
            indices = np.asarray([v.grid_index for v in voxels],dtype=np.int64).reshape(-1,3)
            order = np.lexsort((indices[:,2],indices[:,1],indices[:,0]))
            indices = indices[order]
            colors = np.ones((len(indices),4),dtype=float)
            colors[:,:3] = np.asarray([v.color for v in voxels],dtype=float).reshape(-1,3)[order]
            origin = np.asarray(grid.origin)
            centers = origin + (indices + .5)*grid.voxel_size
            row = [centers,indices,colors,origin.reshape(1,3)]
            for out,value in zip(outputs,row):
                out.append(value if self.output_numpy else value.tolist())
            outputs[4].append(grid.voxel_size)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridOutNode,))
