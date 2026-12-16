"""Headless native object and direct mesh preview benchmarks."""
import bpy
import numpy as np
import open3d as o3d
import json
import statistics
import time
import resource
import gc

bpy.ops.preferences.addon_enable(module='sverchok')
bpy.ops.preferences.addon_enable(module='sverchok_open3d')
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_draw_viewer import prepare_meshes


def grid(n):
    x,y = np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,n))
    vertices = np.column_stack((x.ravel(),y.ravel(),.02*np.sin(x.ravel()*20)*np.cos(y.ravel()*20)))
    a = np.arange(n*n,dtype=np.int32).reshape(n,n)[:-1,:-1].ravel()
    triangles = np.concatenate((np.column_stack((a,a+1,a+n+1)),np.column_stack((a,a+n+1,a+n))))
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(vertices),o3d.utility.Vector3iVector(triangles))
    mesh.paint_uniform_color([.2,.4,.6])
    return mesh


def measure(fn,repeats=3):
    fn()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter()-start)*1000)
    return statistics.median(samples)


def main():
    rows = []
    tree = bpy.data.node_groups.new('Mesh viewer benchmark','SverchCustomTreeType')
    try:
        viewer = tree.nodes.new('SvO3TriangleMeshObjectViewerNode')
        for n in (225,708,1582):
            mesh = grid(n)
            count = len(mesh.triangles)
            row = dict(vertices=len(mesh.vertices),triangles=count)
            for name,limit,edges in [('faces',0,False),('faces_edges',0,True),('limited',100000,False)]:
                def prepare():
                    return prepare_meshes([mesh],(.7,.7,.7,1),True,limit,edges)
                buffers = prepare()
                assert sum(len(t) for v,t,c,e in buffers)==(min(count,limit) if limit else count)
                del buffers
                row[name+'_ms'] = measure(prepare)
            start = time.perf_counter()
            obj, = viewer.sync_meshes([mesh],bpy.context)
            row['native_allocate_ms'] = (time.perf_counter()-start)*1000
            assert len(obj.data.polygons)==count
            data = obj.data
            moved = o3d.geometry.TriangleMesh(mesh).translate((0,0,.1))
            row['native_update_ms'] = measure(lambda:viewer.sync_meshes([moved],bpy.context))
            assert obj.data==data
            first = np.empty(len(data.vertices)*3,dtype=np.float32)
            data.vertices.foreach_get('co',first)
            np.testing.assert_allclose(first.reshape(-1,3)[[0,-1]],np.asarray(moved.vertices)[[0,-1]],atol=1e-6)
            del first
            row['peak_rss_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
            rows.append(row)
            viewer.sync_meshes([],bpy.context)
            del mesh,moved
            gc.collect()
    finally:
        bpy.data.node_groups.remove(tree)
    result = dict(blender=bpy.app.version_string,open3d=o3d.__version__,numpy=np.__version__,results=rows)
    with open('benchmark_mesh_viewers.json','w') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
