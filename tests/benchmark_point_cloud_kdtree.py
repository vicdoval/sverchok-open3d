"""Compare exact Float64 CPU nearest-neighbor queries across backends."""
import json
import platform
import statistics
import time
import numpy as np
import scipy
from scipy.spatial import cKDTree
import open3d as o3d
from threadpoolctl import threadpool_limits

def time_ms(fn,repeats=3):
    fn()
    samples=[]
    for _ in range(repeats):
        start=time.perf_counter()
        fn()
        samples.append((time.perf_counter()-start)*1000)
    return statistics.median(samples)

def build_o3d(points):
    tensor=o3d.core.Tensor(points)
    search=o3d.core.nns.NearestNeighborSearch(tensor)
    assert search.knn_index()
    return search

def query_o3d(search,queries,k):
    ids,d2=search.knn_search(o3d.core.Tensor(queries),k)
    return ids.numpy(),np.sqrt(np.maximum(d2.numpy(),0))

def main():
    rng=np.random.default_rng(42)
    rows=[]
    for n in (100_000,1_000_000):
        points=rng.uniform(-1,1,(n,3))
        # Construction timings include Tensor conversion, not data generation.
        build_s=time_ms(lambda:cKDTree(points,copy_data=True))
        build_o=time_ms(lambda:build_o3d(points))
        rows.append(dict(points=n,operation='build',scipy_ms=build_s,open3d_ms=build_o))
        a=cKDTree(points,copy_data=True)
        b=build_o3d(points)
        for q in (1000,10000,100000):
            queries=rng.uniform(-1,1,(q,3))
            for k in (1,8,32):
                ids,dist=query_o3d(b,queries,k)
                d,i=a.query(queries,k=k,workers=4)
                np.testing.assert_allclose(dist,d.reshape(q,k),rtol=1e-10,atol=1e-12)
                np.testing.assert_array_equal(ids,i.reshape(q,k))
                # Both return NumPy distances and indices. SciPy workers=4;
                # Open3D thread count is controlled by OMP environment when supported.
                s=time_ms(lambda:a.query(queries,k=k,workers=4))
                o=time_ms(lambda:query_o3d(b,queries,k))
                rows.append(dict(points=n,queries=q,k=k,operation='knn',scipy_ms=s,open3d_ms=o,scipy_over_open3d=s/o))
    result=dict(platform=platform.platform(),open3d=o3d.__version__,scipy=scipy.__version__,numpy=np.__version__,scipy_workers=4,open3d_omp_limit=4,results=rows)
    with open('benchmark_point_cloud_kdtree.json','w') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    with threadpool_limits(limits=4):
        main()
