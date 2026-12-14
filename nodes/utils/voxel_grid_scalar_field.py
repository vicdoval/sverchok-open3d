"""Vectorized occupancy fields over a sparse voxel lattice."""
import bpy
import numpy as np
from itertools import product
from bpy.props import EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok.utils.field.scalar import SvScalarField

KEY = np.dtype([('x',np.int64),('y',np.int64),('z',np.int64)])


def keys(indices):
    return np.ascontiguousarray(indices,dtype=np.int64).reshape(-1,3).view(KEY).reshape(-1)


class VoxelOccupancyField(SvScalarField):
    """Snapshot of occupied cell indices; no dense bounding box allocation."""
    def __init__(self, grid, interpolation='CELL', batch_size=65536):
        self.origin = np.asarray(grid.origin,dtype=np.float64).copy()
        self.size = float(grid.voxel_size)
        if not np.isfinite(self.origin).all() or not np.isfinite(self.size) or self.size <= 0:
            raise ValueError('Grid requires finite origin and positive voxel size')
        self.occupied = np.unique(keys([v.grid_index for v in grid.get_voxels()]))
        self.interpolation = interpolation
        self.batch_size = batch_size
        self.__description__ = 'Voxel occupancy (' + interpolation + ')'

    def contains(self, indices):
        query = keys(indices)
        if not len(self.occupied):
            return np.zeros(len(query),dtype=bool)
        i = np.searchsorted(self.occupied,query)
        return (i < len(self.occupied)) & (self.occupied[np.minimum(i,len(self.occupied)-1)] == query)

    def evaluate(self,x,y,z):
        return float(self.evaluate_grid([x],[y],[z])[0])

    def evaluate_grid(self,xs,ys,zs):
        coords = np.broadcast_arrays(xs,ys,zs)
        shape = coords[0].shape
        points = np.stack(coords,axis=-1).reshape(-1,3)
        if not np.isfinite(points).all():
            raise ValueError('Query coordinates must be finite')
        values = np.zeros(len(points),dtype=np.float64)
        for start in range(0,len(points),self.batch_size):
            end = min(start+self.batch_size,len(points))
            local = (points[start:end]-self.origin)/self.size
            if self.interpolation == 'LINEAR':
                local -= .5
            # Open3D cells use int32 indices. Leave one neighbor of margin for interpolation.
            good = np.isfinite(local).all(axis=1) & np.all((local >= -2147483650.) & (local <= 2147483650.),axis=1)
            if not np.any(good):
                continue
            local = local[good]
            base = np.floor(local).astype(np.int64)
            if self.interpolation == 'CELL':
                result = self.contains(base).astype(float)
            else:
                frac = local-base
                result = np.zeros(len(base),dtype=float)
                for corner in product((0,1),repeat=3):
                    corner = np.asarray(corner)
                    weight = np.prod(np.where(corner,frac,1-frac),axis=1)
                    result += weight*self.contains(base+corner)
            values[start+np.flatnonzero(good)] = result
        return values.reshape(shape)


class SvO3VoxelGridScalarFieldNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Expose sparse voxel occupancy as a native Sverchok scalar field."""
    bl_idname = 'SvO3VoxelGridScalarFieldNode'
    bl_label = 'Voxel Grid Scalar Field'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    interpolation: EnumProperty(items=[
        ('CELL','Cell','Piecewise constant occupancy'),
        ('LINEAR','Trilinear','Interpolate occupancy at cell centers')],
        default='LINEAR',update=updateNode)
    batch_size: IntProperty(name='Batch Size',default=65536,min=1,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3VoxelGridSocket','O3D Grid').is_mandatory = True
        self.outputs.new('SvScalarFieldSocket','Field')

    def draw_buttons(self,context,layout):
        layout.prop(self,'interpolation',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'batch_size')
        layout.prop(self,'list_match')

    def process_data(self,params):
        fields = {}
        result = []
        for grid in params[0]:
            key = id(grid)
            if key not in fields:
                fields[key] = VoxelOccupancyField(grid,self.interpolation,self.batch_size)
            result.append(fields[key])
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelGridScalarFieldNode,))
