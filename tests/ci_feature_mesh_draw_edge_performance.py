import numpy as np
from statistics import median
from time import perf_counter
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_draw_viewer import unique_triangle_edges

def reference(t):
    edges = np.concatenate((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]))
    edges.sort(axis=1)
    return np.unique(edges,axis=0)

rng = np.random.default_rng(42)
for t in (np.empty((0,3),dtype=np.int32),
          np.array([[0,1,2],[2,1,0],[1,1,2],[0,2147483647,3]],dtype=np.int32),
          rng.integers(0,100,(10000,3),dtype=np.int32)):
    before=t.copy()
    np.testing.assert_array_equal(unique_triangle_edges(t),reference(t))
    np.testing.assert_array_equal(t,before)
    assert unique_triangle_edges(t).dtype==np.int32

for n in (225,708):
    a=np.arange(n*n,dtype=np.int32).reshape(n,n)[:-1,:-1].ravel()
    t=np.concatenate((np.column_stack((a,a+1,a+n+1)),np.column_stack((a,a+n+1,a+n))))
    timings=[]
    for fn in (reference,unique_triangle_edges):
        samples=[]
        for _ in range(3):
            start=perf_counter()
            result=fn(t)
            samples.append((perf_counter()-start)*1000)
        timings.append(median(samples))
        if fn is reference:
            expected=result
        else:
            np.testing.assert_array_equal(result,expected)
    print(f'EDGE BENCH {len(t)}: old={timings[0]:.3f}ms new={timings[1]:.3f}ms speedup={timings[0]/timings[1]:.2f}x')
