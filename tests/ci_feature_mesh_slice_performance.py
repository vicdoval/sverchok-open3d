import numpy as np
import open3d as o3d
from statistics import median
from time import perf_counter
from sverchok_open3d.nodes.triangle_mesh.mesh_slice import slice_mesh

def reference_slice(mesh, point, normal, offsets):
    """Return one independent line network per signed plane offset."""
    point = np.asarray(point, dtype=np.float64).reshape(3)
    normal = np.asarray(normal, dtype=np.float64).reshape(3)
    length = np.linalg.norm(normal)
    offsets = np.asarray(offsets, dtype=np.float64).reshape(-1)
    if not np.isfinite(point).all() or not np.isfinite(length) or length == 0:
        raise ValueError('Plane point and nonzero normal must be finite')
    if not np.isfinite(offsets).all():
        raise ValueError('Offsets must be finite')
    normal = normal / length
    if not len(mesh.triangles):
        return [(np.empty((0,3)), np.empty((0,2), dtype=np.int64)) for _ in offsets]
    tensor = o3d.t.geometry.TriangleMesh.from_legacy(mesh)
    p = o3d.core.Tensor(point.astype(np.float32))
    n = o3d.core.Tensor(normal.astype(np.float32))
    result = []
    # Separate calls retain the identity of empty, repeated and unordered sections.
    for offset in offsets:
        lines = tensor.slice_plane(p, n, [float(offset)])
        verts = lines.point.positions.numpy() if 'positions' in lines.point else np.empty((0,3))
        edges = lines.line.indices.numpy() if 'indices' in lines.line else np.empty((0,2), dtype=np.int64)
        result.append((verts.reshape(-1,3), edges.reshape(-1,2)))
    return result

box = o3d.geometry.TriangleMesh.create_box()
sphere = o3d.geometry.TriangleMesh.create_sphere(resolution=30)
for mesh in (box,sphere,o3d.geometry.TriangleMesh()):
    for point,normal in [([0,0,0],[0,0,1]),([.3,.5,.7],[1,2,-3])]:
        offsets = [-100,-1,-.2,0,.2,1,100,.2,0]
        expected = reference_slice(mesh,point,normal,offsets)
        got = slice_mesh(mesh,point,normal,offsets)
        for (v,e),(a,b) in zip(got,expected):
            np.testing.assert_array_equal(v,a)
            np.testing.assert_array_equal(e,b)
            if len(v):
                assert v.dtype==a.dtype and e.dtype==b.dtype
        assert not np.shares_memory(got[4][0],got[7][0])
        assert not np.shares_memory(got[4][1],got[7][1])
assert slice_mesh(box,[0,0,0],[0,0,1],[])==[]

# Plane identity must survive very close, boundary and large-coordinate cases.
mesh = o3d.geometry.TriangleMesh.create_box().translate((10000,10000,10000))
offsets = [-.1,0,.0001,.5,1,1.0001,2,.5]
for (v,e),(a,b) in zip(slice_mesh(mesh,[10000]*3,[0,0,1],offsets),
                     reference_slice(mesh,[10000]*3,[0,0,1],offsets)):
    np.testing.assert_array_equal(v,a)
    np.testing.assert_array_equal(e,b)

mesh = o3d.geometry.TriangleMesh.create_sphere(resolution=60)
offsets = np.tile([-3,-.75,-.25,0,.25,.75,3],12)
timings = []
for fn in (reference_slice,slice_mesh):
    samples=[]
    for _ in range(3):
        start=perf_counter()
        fn(mesh,[0,0,0],[0,0,1],offsets)
        samples.append((perf_counter()-start)*1000)
    timings.append(median(samples))
print(f'SLICE BENCH {len(offsets)} offsets: old={timings[0]:.3f}ms new={timings[1]:.3f}ms speedup={timings[0]/timings[1]:.2f}x')
