"""Solid voxelization on an explicit shared lattice using batched occupancy."""
import bpy
import numpy as np
from math import prod
from bpy.props import FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_scene


def solid_voxelize(mesh, size, origin, max_cells, batch_size, samples):
    origin = np.asarray(origin, dtype=np.float64).reshape(3)
    if not np.isfinite(origin).all() or not np.isfinite(size) or size <= 0:
        raise ValueError('Origin and positive Voxel Size must be finite')
    grid = o3d.geometry.VoxelGrid()
    grid.origin = origin
    grid.voxel_size = float(size)
    if not len(mesh.triangles):
        return grid
    vertices = np.asarray(mesh.vertices)
    if not np.isfinite(vertices).all():
        raise ValueError('Mesh coordinates must be finite')
    if not mesh.is_watertight():
        raise ValueError('Solid voxelization requires a watertight mesh')
    lo = np.ceil((vertices.min(axis=0) - origin) / size - .5)
    hi = np.floor((vertices.max(axis=0) - origin) / size - .5)
    if not np.isfinite(lo).all() or not np.isfinite(hi).all():
        raise ValueError('Voxel index range is not finite')
    if np.any(hi < lo):
        return grid
    info = np.iinfo(np.int32)
    if np.any(lo < info.min) or np.any(hi > info.max):
        raise OverflowError('Voxel indices exceed Open3D int32 range')
    lo, hi = lo.astype(np.int64), hi.astype(np.int64)
    shape = tuple(int(v) for v in hi - lo + 1)
    total = prod(shape)
    if total > max_cells:
        raise ValueError(f'Candidate cell count {total:,} exceeds limit {max_cells:,}')
    scene = make_scene(mesh)
    samples = samples if samples % 2 else samples + 1
    color = np.array([.5,.5,.5])
    # Generate only one block of candidate centers, never a dense 3D array.
    for start in range(0, total, batch_size):
        flat = np.arange(start, min(start + batch_size, total), dtype=np.int64)
        ids = np.stack(np.unravel_index(flat, shape), axis=1) + lo
        centers = origin + (ids + .5) * size
        query = o3d.core.Tensor(centers.astype(np.float32))
        inside = scene.compute_occupancy(query, nsamples=samples).numpy() > .5
        for cell in ids[inside].astype(np.int32):
            grid.add_voxel(o3d.geometry.Voxel(cell, color))
    return grid


class SvO3SolidVoxelizeNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Fill voxel cells whose centers lie inside a closed triangle mesh."""
    bl_idname = 'SvO3SolidVoxelizeNode'
    bl_label = 'Solid Voxelize'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']
    voxel_size: FloatProperty(name='Voxel Size', default=.1, min=1e-8, update=updateNode)
    max_cells: IntProperty(name='Max Candidate Cells', default=2000000, min=1, update=updateNode)
    batch_size: IntProperty(name='Batch Size', default=65536, min=1, update=updateNode)
    samples: IntProperty(name='Ray Samples', default=3, min=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        s = self.inputs.new('SvStringsSocket','Voxel Size')
        s.prop_name = 'voxel_size'
        s.nesting_level = 1
        s.pre_processing = 'ONE_ITEM'
        origin = self.inputs.new('SvVerticesSocket','Origin')
        origin.use_prop = True
        origin.default_property = (0,0,0)
        origin.nesting_level = 2
        origin.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3VoxelGridSocket','O3D Grid')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'max_cells')
        layout.prop(self,'batch_size')
        layout.prop(self,'samples')
        layout.prop(self,'list_match')

    def process_data(self, params):
        return [solid_voxelize(mesh,float(size),origin,self.max_cells,self.batch_size,self.samples)
                for mesh,size,origin in zip(*params)]


register, unregister = bpy.utils.register_classes_factory((SvO3SolidVoxelizeNode,))
