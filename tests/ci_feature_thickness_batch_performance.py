import numpy as np
import open3d as o3d
from statistics import median
from time import perf_counter
from sverchok_open3d.nodes.triangle_mesh.mesh_thickness import format_thickness
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene

def reference(result,origins,unit,epsilon):
    splits = result['ray_splits'].numpy().astype(np.int64)
    t = result['t_hit'].numpy()
    geom = result['geometry_ids'].numpy()
    faces = result['primitive_ids'].numpy()
    n = len(origins)
    valid = np.zeros(n,dtype=bool)
    thickness = np.full(n,np.nan)
    entry = np.full((n,3),np.nan)
    exit = entry.copy()
    mesh_ids = np.full(n,-1,dtype=np.int64)
    entry_faces = mesh_ids.copy()
    exit_faces = mesh_ids.copy()
    for i,(start,end) in enumerate(zip(splits[:-1],splits[1:])):
        order = np.argsort(t[start:end],kind='stable') + start
        order = order[np.isfinite(t[order]) & (t[order] > epsilon)]
        if len(order) < 2:
            continue
        first = order[0]
        same = order[(geom[order] == geom[first]) & (t[order] > t[first]+epsilon)]
        if not len(same):
            continue
        second = same[0]
        valid[i] = True
        thickness[i] = float(t[second])-float(t[first])
        entry[i] = origins[i]+float(t[first])*unit[i]
        exit[i] = origins[i]+float(t[second])*unit[i]
        mesh_ids[i] = geom[first]
        entry_faces[i] = faces[first]
        exit_faces[i] = faces[second]
    return valid,thickness,entry,exit,mesh_ids,entry_faces,exit_faces

def compare(result,origins,unit,epsilon):
    a=reference(result,origins,unit,epsilon)
    b=format_thickness(result,origins,unit,epsilon)
    for x,y in zip(a,b):
        np.testing.assert_array_equal(x,y)

# Synthetic hits: ties, another mesh between entry/exit, invalid distances,
# near-origin hits, misses and a ray with only one hit.
t=np.array([3,1,1,2,4,0,1e-8,1,1.0000001,2,np.inf,np.nan,2],dtype=np.float32)
fake={k:o3d.core.Tensor(v) for k,v in {
    'ray_splits':np.array([0,5,5,12,13],dtype=np.uint32),
    't_hit':t,
    'geometry_ids':np.array([0,0,0,1,0,0,0,1,1,1,1,1,0],dtype=np.uint32),
    'primitive_ids':np.arange(len(t),dtype=np.uint32)}.items()}
origins=np.zeros((4,3))
unit=np.tile([1.,0,0],(4,1))
for eps in (0.,1e-6,.5):
    compare(fake,origins,unit,eps)

scene=make_combined_scene([o3d.geometry.TriangleMesh.create_box(width=2),
    o3d.geometry.TriangleMesh.create_box(width=.5).translate((1,0,0))])
rng=np.random.default_rng(42)
for n in (10000,100000):
    origins=np.column_stack((np.full(n,-1),rng.uniform(-.2,1.2,(n,2))))
    unit=np.tile([1.,0,0],(n,1))
    result=scene.list_intersections(o3d.core.Tensor(np.concatenate((origins,unit),axis=1).astype(np.float32)))
    compare(result,origins,unit,1e-6)
    times=[]
    for fn in (reference,format_thickness):
        samples=[]
        for _ in range(3):
            start=perf_counter()
            fn(result,origins,unit,1e-6)
            samples.append((perf_counter()-start)*1000)
        times.append(median(samples))
    print(f'THICKNESS FORMAT {n} rays: old={times[0]:.3f}ms new={times[1]:.3f}ms speedup={times[0]/times[1]:.2f}x')
