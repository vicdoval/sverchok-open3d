"""Headless benchmark for point cloud viewer CPU preparation and object writes."""
import gc
import json
import platform
import resource
import statistics
import time

import bpy
import numpy as np
import open3d as o3d

bpy.ops.preferences.addon_enable(module='sverchok')
bpy.ops.preferences.addon_enable(module='sverchok_open3d')
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import prepare_points


def measure(fn,repeats=3):
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter()-start)
    return 1000*statistics.median(samples)


def main():
    rng = np.random.default_rng(42)
    rows = []
    tree = bpy.data.node_groups.new('Point viewer benchmark','SverchCustomTreeType')
    try:
        viewer = tree.nodes.new('SvO3PointCloudObjectViewerNode')
        for n in (1_000_000,5_000_000,10_000_000):
            c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(rng.random((n,3))))
            c.colors = o3d.utility.Vector3dVector(rng.random((n,3)))
            c.normals = o3d.utility.Vector3dVector(np.tile([0.,0.,1.],(n,1)))
            for limit in (1_000_000,0):
                p,col = prepare_points([c],(.5,.5,.5),True,limit)
                count = min(n,limit) if limit else n
                assert len(p)==len(col)==count
                np.testing.assert_allclose(p[0],np.asarray(c.points)[0],atol=1e-6)
                del p,col
                t = measure(lambda: prepare_points([c],(.5,.5,.5),True,limit))
                rows.append(dict(points=n,display_points=count,operation='draw_cpu_preparation',milliseconds=t))
            # New count: measures native allocation and bulk attribute writes.
            start = time.perf_counter()
            obj, = viewer.sync_clouds([c],bpy.context)
            rows.append(dict(points=n,operation='native_allocate_and_write',milliseconds=(time.perf_counter()-start)*1000))
            assert obj.type == 'POINTCLOUD' and len(obj.data.points)==n
            data = obj.data
            t = measure(lambda: viewer.sync_clouds([c],bpy.context))
            assert obj.data == data
            rows.append(dict(points=n,operation='native_same_size_update',milliseconds=t))
            a = np.empty(n*3,dtype=np.float32)
            data.attributes['position'].data.foreach_get('vector',a)
            np.testing.assert_allclose(a.reshape(-1,3)[[0,-1]],np.asarray(c.points)[[0,-1]],atol=1e-6)
            del a
            rows.append(dict(points=n,operation='process_peak_rss',mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
            viewer.sync_clouds([],bpy.context)
            del c
            gc.collect()
    finally:
        bpy.data.node_groups.remove(tree)
    result=dict(blender=bpy.app.version_string,open3d=o3d.__version__,numpy=np.__version__,platform=platform.platform(),results=rows)
    with open('benchmark_point_cloud_viewers.json','w') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__ == '__main__':
    main()
