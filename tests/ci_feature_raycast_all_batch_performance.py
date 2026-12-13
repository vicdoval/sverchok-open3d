import numpy as np
import open3d as o3d
from statistics import median
from time import perf_counter
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene
from sverchok_open3d.nodes.triangle_mesh.mesh_raycast_all import format_intersections

def reference(result,origins,directions,output_numpy):
    splits=result['ray_splits'].numpy().astype(np.int64)
    t=result['t_hit'].numpy()
    faces=result['primitive_ids'].numpy().astype(np.int64)
    meshes=result['geometry_ids'].numpy().astype(np.int64)
    uv=result['primitive_uvs'].numpy()
    convert=lambda a:a if output_numpy else a.tolist()
    row=[convert(np.diff(splits)),[],[],[],[],[]]
    for i,(start,end) in enumerate(zip(splits[:-1],splits[1:])):
        order=np.argsort(t[start:end],kind='stable')+start
        dist=t[order]
        pos=origins[i]+dist[:,None]*directions[i]
        for out,value in zip(row[1:],[pos,dist,faces[order],meshes[order],uv[order]]):
            out.append(convert(value))
    return row

scene=make_combined_scene([o3d.geometry.TriangleMesh.create_box(),
    o3d.geometry.TriangleMesh.create_box().translate((3,0,0))])
rng=np.random.default_rng(42)
origins=np.column_stack((np.full(2000,-1),rng.uniform(-.2,1.2,(2000,2)))).astype(np.float32)
directions=np.tile([1.,0,0],(len(origins),1)).astype(np.float32)
result=scene.list_intersections(o3d.core.Tensor(np.concatenate((origins,directions),axis=1)))
for numpy in (False,True):
    a=reference(result,origins,directions,numpy)
    b=format_intersections(result,origins,directions,numpy)
    np.testing.assert_array_equal(a[0],b[0])
    for aa,bb in zip(a[1:],b[1:]):
        assert len(aa)==len(bb)==len(origins)
        for av,bv in zip(aa,bb):
            np.testing.assert_array_equal(av,bv)
            if numpy:
                assert av.dtype==bv.dtype and av.shape==bv.shape
    # Explicit unsorted and tied hits, including misses.
    fake={k:o3d.core.Tensor(v) for k,v in {
        'ray_splits':np.array([0,3,3,5],dtype=np.uint32),
        't_hit':np.array([2,1,1,4,0],dtype=np.float32),
        'primitive_ids':np.array([0,1,2,3,4],dtype=np.uint32),
        'geometry_ids':np.array([0,0,1,0,1],dtype=np.uint32),
        'primitive_uvs':np.zeros((5,2),dtype=np.float32)}.items()}
    a=reference(fake,origins[:3],directions[:3],numpy)
    b=format_intersections(fake,origins[:3],directions[:3],numpy)
    for aa,bb in zip(a[1:],b[1:]):
        for av,bv in zip(aa,bb):
            np.testing.assert_array_equal(av,bv)

for n in (10000,100000):
    origins=np.column_stack((np.full(n,-1),rng.uniform(-.2,1.2,(n,2)))).astype(np.float32)
    directions=np.tile([1.,0,0],(n,1)).astype(np.float32)
    result=scene.list_intersections(o3d.core.Tensor(np.concatenate((origins,directions),axis=1)))
    for numpy in (False,True):
        times=[]
        for fn in (reference,format_intersections):
            samples=[]
            for _ in range(3):
                start=perf_counter()
                out=fn(result,origins,directions,numpy)
                samples.append((perf_counter()-start)*1000)
                del out
            times.append(median(samples))
        print(f'ALL HIT FORMAT {n} rays numpy={numpy}: old={times[0]:.3f}ms new={times[1]:.3f}ms speedup={times[0]/times[1]:.2f}x')
