import bpy
import numpy as np
import open3d as o3d
from time import perf_counter
from sverchok_open3d.nodes.utils.voxel_grid_morphology import morphology, dense_morphology
from sverchok_open3d.utils.voxel_grid import voxel_map

def make(cells):
    g = o3d.geometry.VoxelGrid()
    g.origin = np.array([3.,-4.,2.])
    g.voxel_size = .25
    for cell in cells:
        g.add_voxel(o3d.geometry.Voxel(np.asarray(cell,dtype=np.int32),np.array([.2,.4,.6])))
    return g

rng = np.random.default_rng(42)
cube = {(x,y,z) for x in range(-5,7) for y in range(10) for z in range(9)}
holes = {tuple(row) for row in rng.integers([-5,0,0],[7,10,9],(200,3))}
cells = cube-holes
grid = make(cells)
for conn in ('6','26'):
    for op in ('DILATE','ERODE','OPEN','CLOSE'):
        for it in (1,2):
            assert dense_morphology(cells,op,conn,it,100000,'DENSE') is not None
            a = voxel_map(morphology(grid,op,conn,it,100000,'SPARSE'))
            b = voxel_map(morphology(grid,op,conn,it,100000,'DENSE'))
            assert a.keys() == b.keys(), (conn,op,it)
            for k in a:
                np.testing.assert_array_equal(a[k],b[k])
far = {(0,0,0),(1000000,1000000,1000000)}
assert dense_morphology(far,'DILATE','26',1,100000,'DENSE') is None
for backend in ('DENSE','SPARSE'):
    try:
        morphology(make([(0,0,0)]),'CLOSE','26',1,10,backend)
    except ValueError as exc:
        assert 'Max Cells' in str(exc)
    else:
        raise AssertionError('Intermediate expansion was not guarded')
assert set(voxel_map(grid)) == cells

# Report practical full-operation timings, without a flaky speed threshold.
from statistics import median
grid = make({(x,y,z) for x in range(25) for y in range(25) for z in range(25)})
for op in ('DILATE','ERODE','CLOSE'):
    times = {}
    for backend in ('SPARSE','AUTO'):
        morphology(grid,op,'26',2,100000,backend)
        samples = []
        for _ in range(3):
            start = perf_counter()
            morphology(grid,op,'26',2,100000,backend)
            samples.append((perf_counter()-start)*1000)
        times[backend] = median(samples)
    print(f'MORPH BENCH {op} 15625 cells: sparse={times["SPARSE"]:.3f}ms auto={times["AUTO"]:.3f}ms speedup={times["SPARSE"]/times["AUTO"]:.2f}x')
