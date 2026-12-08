"""Sparse voxel morphology on a fixed integer lattice."""
from itertools import product
import bpy
import numpy as np
from bpy.props import EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.voxel_grid import voxel_map


def morphology(grid, operation, connectivity, iterations, max_cells):
    size = float(grid.voxel_size)
    origin = np.asarray(grid.origin)
    if not np.isfinite(size) or size <= 0 or not np.isfinite(origin).all():
        raise ValueError('Grid requires a finite origin and positive voxel size')
    if iterations < 0 or max_cells < 1:
        raise ValueError('Invalid iterations or cell limit')
    colors = voxel_map(grid)
    cells = set(colors)
    if len(cells) > max_cells:
        raise ValueError('Input exceeds Max Cells')
    neighbors = tuple(d for d in product((-1,0,1), repeat=3)
                      if any(d) and (connectivity == '26' or sum(map(abs,d)) == 1))

    def dilate(cells):
        result = set(cells)
        for x,y,z in cells:
            for dx,dy,dz in neighbors:
                result.add((x+dx,y+dy,z+dz))
                if len(result) > max_cells:
                    raise ValueError('Dilation exceeds Max Cells')
        return result

    def erode(cells):
        return {(x,y,z) for x,y,z in cells
                if all((x+dx,y+dy,z+dz) in cells for dx,dy,dz in neighbors)}

    stages = {'DILATE': (dilate,), 'ERODE': (erode,),
              'OPEN': (erode,dilate), 'CLOSE': (dilate,erode)}[operation]
    for stage in stages:
        for _ in range(iterations):
            if not cells:
                break
            cells = stage(cells)
    result = o3d.geometry.VoxelGrid()
    result.origin = origin.copy()
    result.voxel_size = size
    neutral = np.array([.5,.5,.5])
    limits = np.iinfo(np.int32)
    for cell in sorted(cells):
        if any(v < limits.min or v > limits.max for v in cell):
            raise OverflowError('Voxel index exceeds Open3D int32 range')
        result.add_voxel(o3d.geometry.Voxel(np.asarray(cell,dtype=np.int32),
                                          colors.get(cell,neutral)))
    return result


class SvO3VoxelGridMorphologyNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Dilate, erode, open or close a sparse voxel grid."""
    bl_idname = 'SvO3VoxelGridMorphologyNode'
    bl_label = 'Voxel Grid Morphology'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    operation: EnumProperty(items=[
        ('DILATE','Dilation','Expand occupied cells'),
        ('ERODE','Erosion','Remove boundary cells'),
        ('OPEN','Opening','Erosion followed by dilation'),
        ('CLOSE','Closing','Dilation followed by erosion')],
        default='DILATE',update=updateNode)
    connectivity: EnumProperty(name='Connectivity',items=[
        ('6','6 Neighbors','Face neighbors'),
        ('26','26 Neighbors','Face, edge and corner neighbors')],
        default='6',update=updateNode)
    iterations: IntProperty(name='Iterations',default=1,min=0,update=updateNode)
    max_cells: IntProperty(name='Max Cells',default=2000000,min=1,update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3VoxelGridSocket','Grid').is_mandatory = True
        s = self.inputs.new('SvStringsSocket','Iterations')
        s.prop_name = 'iterations'
        s.nesting_level = 1
        s.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3VoxelGridSocket','Grid')

    def draw_buttons(self, context, layout):
        layout.prop(self,'operation',text='')
        layout.prop(self,'connectivity')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'max_cells')
        layout.prop(self,'list_match')

    def process_data(self, params):
        return [morphology(grid,self.operation,self.connectivity,int(iterations),self.max_cells)
                for grid,iterations in zip(*params)]


register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridMorphologyNode,))
