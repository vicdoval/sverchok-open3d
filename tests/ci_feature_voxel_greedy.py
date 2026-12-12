import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.voxel_grid import grid_surface, grid_surface_greedy

def make(cells):
    g = o3d.geometry.VoxelGrid()
    g.origin = np.array([3.,-4.,2.])
    g.voxel_size = .25
    for cell in cells:
        g.add_voxel(o3d.geometry.Voxel(np.asarray(cell,dtype=np.int32),np.ones(3)))
    return g

def area_volume(v,f):
    tri = v[np.concatenate((f[:,[0,1,2]],f[:,[0,2,3]]))]
    area = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).sum()/2
    volume = np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
    return area,volume

tree = bpy.data.node_groups.new('Greedy voxel CI','SverchCustomTreeType')
try:
    box = {(x,y,z) for x in range(-2,8) for y in range(6) for z in range(4)}
    grid = make(box)
    node = tree.nodes.new('SvO3VoxelGridSurfaceNode')
    node.output_numpy = True
    assert node.method == 'CELLS'
    old_v,old_f = node.process_data([[grid]])
    assert len(old_f[0]) == 248
    node.method = 'GREEDY'
    vs,fs = node.process_data([[grid]])
    assert vs[0].shape == (8,3) and fs[0].shape == (6,4)
    np.testing.assert_allclose(area_volume(vs[0],fs[0]),area_volume(old_v[0],old_f[0]),atol=1e-10)
    rng = np.random.default_rng(42)
    irregular = {tuple(row) for row in rng.integers(-4,5,(300,3))}
    for cells in (irregular,box-{(0,0,0),(1,1,1)},set()):
        grid = make(cells)
        v,f = grid_surface_greedy(grid)
        a,b = grid_surface(grid)
        np.testing.assert_allclose(area_volume(v,f),area_volume(a,b),atol=1e-9)
        assert len(f) <= len(b)
        assert len(grid.get_voxels()) == len(cells)
        np.testing.assert_array_equal(grid_surface_greedy(grid)[1],f)
finally:
    bpy.data.node_groups.remove(tree)
