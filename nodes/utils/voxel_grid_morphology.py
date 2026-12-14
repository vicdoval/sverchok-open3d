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


def dense_morphology(cells, operation, connectivity, iterations, max_cells, backend='AUTO'):
    """Return a cell set, or None when a bounded dense path is unsuitable."""
    if backend == 'SPARSE' or not cells or iterations == 0:
        return None
    try:
        from scipy import ndimage
    except ImportError:
        return None
    from math import prod
    indices = np.asarray(list(cells),dtype=np.int64)
    # Pad the input by the largest possible growth; no wrap at array edges.
    pad = iterations if operation in ('DILATE','CLOSE','OPEN') else 0
    lo = indices.min(axis=0) - pad
    hi = indices.max(axis=0) + pad
    shape = tuple(int(v) for v in hi-lo+1)
    count = prod(shape)
    # Hard cap on dense allocation, and avoid wasting memory on sparse grids.
    if count > min(8_000_000, max_cells*8) or count > max(4096, len(cells)*16):
        return None
    if backend == 'AUTO' and len(cells) < 512:
        return None
    mask = np.zeros(shape,dtype=bool)
    mask[tuple((indices-lo).T)] = True
    structure = ndimage.generate_binary_structure(3,1 if connectivity == '6' else 3)
    stages = {'DILATE': (ndimage.binary_dilation,), 'ERODE': (ndimage.binary_erosion,),
              'OPEN': (ndimage.binary_erosion,ndimage.binary_dilation),
              'CLOSE': (ndimage.binary_dilation,ndimage.binary_erosion)}[operation]
    for stage in stages:
        for _ in range(iterations):
            mask = stage(mask, structure=structure, border_value=0)
            occupied = np.count_nonzero(mask)
            if occupied > max_cells:
                raise ValueError('Dilation exceeds Max Cells')
            if not occupied:
                break
    return {tuple(int(v) for v in row) for row in np.argwhere(mask)+lo}


def morphology(grid, operation, connectivity, iterations, max_cells, backend='AUTO'):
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
    dense = dense_morphology(cells, operation, connectivity, iterations, max_cells, backend)
    if dense is not None:
        cells = dense
    else:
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
        self.inputs.new('SvO3VoxelGridSocket','O3D Grid').is_mandatory = True
        s = self.inputs.new('SvStringsSocket','Iterations')
        s.prop_name = 'iterations'
        s.nesting_level = 1
        s.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3VoxelGridSocket','O3D Grid')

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
