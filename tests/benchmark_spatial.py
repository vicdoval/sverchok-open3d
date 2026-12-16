"""Compare Blender BVHTree with Open3D CPU raycasting, including input conversion."""
import json
import platform
import statistics
import time
import bpy
import numpy as np
import open3d as o3d
from mathutils.bvhtree import BVHTree

THREADS = 4
REPEATS = 3

def measure(fn):
    fn()
    samples = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter()-start)
    return 1000*statistics.median(samples)

def run():
    rng = np.random.default_rng(42)
    rows = []
    for resolution in (16,64,128):
        mesh = o3d.geometry.TriangleMesh.create_sphere(resolution=resolution)
        vertices = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.triangles)
        def blender_build():
            return BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)
        def open3d_build():
            s = o3d.t.geometry.RaycastingScene(nthreads=THREADS)
            s.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
            # Force lazy acceleration build, with one warm-up query.
            s.compute_distance(o3d.core.Tensor([[2.,0.,0.]],dtype=o3d.core.Dtype.Float32),nthreads=THREADS)
            return s
        b = blender_build()
        o = open3d_build()
        # The Blender constructor builds immediately, so give both one probe.
        def b_build_probe():
            tree = blender_build()
            tree.find_nearest((2.,0.,0.))
        rows.append(dict(triangles=len(faces),queries=1,operation='build_and_probe',
                         blender_ms=measure(b_build_probe),open3d_ms=measure(open3d_build)))
        for n in (1000,10000,100000):
            points = rng.uniform(-2,2,(n,3)).astype(np.float32)
            origins = rng.normal(size=(n,3))
            origins /= np.linalg.norm(origins,axis=1)[:,None]
            origins = (origins*2).astype(np.float32)
            directions = -origins/2
            # Half the rays point away, to exercise misses.
            directions[::2] *= -1
            def bd():
                return np.array([b.find_nearest(p)[3] for p in points.tolist()])
            def od():
                return o.compute_distance(o3d.core.Tensor(points),nthreads=THREADS).numpy()
            def br():
                return np.array([v[3] if v[0] is not None else np.inf
                                 for v in (b.ray_cast(p,d) for p,d in zip(origins.tolist(),directions.tolist()))])
            def ore():
                rays = o3d.core.Tensor(np.concatenate((origins,directions),axis=1))
                return o.cast_rays(rays,nthreads=THREADS)['t_hit'].numpy()
            # Verify against the same triangulated surface before timing.
            np.testing.assert_allclose(od(),bd(),atol=2e-5,rtol=2e-5)
            aa,bb = ore(),br()
            np.testing.assert_array_equal(np.isfinite(aa),np.isfinite(bb))
            np.testing.assert_allclose(aa,bb,atol=2e-5,rtol=2e-5)
            for name,bfn,ofn in [('distance',bd,od),('raycast',br,ore)]:
                bt,ot = measure(bfn),measure(ofn)
                rows.append(dict(triangles=len(faces),queries=n,operation=name,
                                 blender_ms=bt,open3d_ms=ot,blender_over_open3d=bt/ot))
    # Separate large-ray benchmark: identical inputs, same scene, explicit query threads.
    # Do not repeat the expensive million-point nearest-distance loop.
    mesh = o3d.geometry.TriangleMesh.create_sphere(resolution=128)
    vertices = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.triangles)
    b = BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)
    o = o3d.t.geometry.RaycastingScene(nthreads=THREADS)
    o.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    n = 1_000_000
    origins = rng.normal(size=(n,3))
    origins /= np.linalg.norm(origins,axis=1)[:,None]
    origins = (origins*2).astype(np.float32)
    directions = -origins/2
    directions[::2] *= -1
    def br_large():
        return np.array([hit[3] if hit[0] is not None else np.inf
                         for hit in (b.ray_cast(p,d) for p,d in zip(origins.tolist(),directions.tolist()))])
    def or_large(threads):
        rays = o3d.core.Tensor(np.concatenate((origins,directions),axis=1))
        return o.cast_rays(rays,nthreads=threads)['t_hit'].numpy()
    baseline = br_large()
    bt = measure(br_large)
    for threads in (1,2,4):
        result = or_large(threads)
        np.testing.assert_array_equal(np.isfinite(result),np.isfinite(baseline))
        np.testing.assert_allclose(result,baseline,atol=2e-5,rtol=2e-5)
        ot = measure(lambda: or_large(threads))
        rows.append(dict(triangles=len(faces),queries=n,operation='raycast_thread_scaling',
                         open3d_threads=threads,blender_ms=bt,open3d_ms=ot,blender_over_open3d=bt/ot))
    result=dict(blender=bpy.app.version_string,open3d=o3d.__version__,numpy=np.__version__,
                machine=platform.machine(),cpu=platform.processor(),open3d_threads=THREADS,
                repeats=REPEATS,results=rows)
    with open('benchmark_spatial.json','w') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__ == '__main__':
    run()
