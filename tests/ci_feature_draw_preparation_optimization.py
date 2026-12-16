import numpy as np
import open3d as o3d
from time import perf_counter
from statistics import median
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import prepare_points
from sverchok_open3d.utils.point_cloud_viewer import attribute_group, match_values, rgba

def reference_prepare(clouds, color, use_colors=True, max_points=1000000, color_groups=None):
    """Sample across the entire input deterministically and retain point colors."""
    clouds = list(clouds)
    counts = [len(c.points) for c in clouds]
    total = sum(counts)
    limit = min(total,max_points) if max_points > 0 else total
    if not limit:
        return np.empty((0,3),dtype=np.float32),np.empty((0,4),dtype=np.float32)
    positions = np.empty((limit,3),dtype=np.float32)
    colors = np.ones((limit,4),dtype=np.float32)
    colors[:,:3] = color[:3]
    # Globally uniform index sampling without constructing the full concatenation.
    selected = (np.arange(limit,dtype=np.int64)*total)//limit
    offset = 0
    for i,(cloud,count) in enumerate(zip(clouds,counts)):
        a,b = np.searchsorted(selected,[offset,offset+count])
        ids = selected[a:b]-offset
        positions[a:b] = np.asarray(cloud.points)[ids]
        override = match_values(attribute_group(color_groups,i),count,4,indices=ids)
        if override is not None:
            colors[a:b] = rgba(override)
        elif use_colors and cloud.has_colors():
            colors[a:b,:3] = np.asarray(cloud.colors)[ids]
        offset += count
    valid = np.isfinite(positions).all(axis=1) & np.isfinite(colors).all(axis=1)
    return positions[valid], np.clip(colors[valid],0,1)

def cloud(n,rng,colored=True):
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(rng.normal(size=(n,3))))
    if colored:
        c.colors = o3d.utility.Vector3dVector(rng.uniform(-.2,1.2,(n,3)))
    return c

rng = np.random.default_rng(42)
a,b,c = cloud(23,rng),cloud(0,rng),cloud(17,rng,False)
np.asarray(a.points)[2,0] = np.nan
for limit in (0,1,7,40,100):
    for use in (True,False):
        for colors in (None, [[[.2,.3,.4,.5],[1,0,0,1]],[],[[.5,.4,.3]]]):
            args = ([a,b,c],(.7,.6,.5),use,limit,colors)
            want = reference_prepare(*args)
            got = prepare_points(*args)
            for x,y in zip(want,got):
                np.testing.assert_array_equal(x,y)
                assert y.dtype == np.float32

# Practical preparation comparison with unchanged source and exact output.
large = cloud(1_000_000,rng)
for limit in (0,100_000):
    times = {}
    for name,fn in [('old',reference_prepare),('new',prepare_points)]:
        fn([large],(.5,.5,.5),True,limit)
        samples = []
        for _ in range(3):
            start = perf_counter()
            fn([large],(.5,.5,.5),True,limit)
            samples.append((perf_counter()-start)*1000)
        times[name] = median(samples)
    print(f'DRAW BENCH limit={limit}: old={times["old"]:.3f}ms new={times["new"]:.3f}ms speedup={times["old"]/times["new"]:.2f}x')
