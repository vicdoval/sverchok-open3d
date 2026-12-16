import bpy
import copy
import numpy as np
import open3d as o3d
from statistics import median
from time import perf_counter
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_separate import extract_components

def boxes(count):
    base = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    base.compute_vertex_normals()
    base.compute_triangle_normals()
    base.paint_uniform_color([.2,.4,.6])
    points = np.tile(np.asarray(base.vertices),(count,1))
    points[:,0] += np.repeat(np.arange(count)*3.,8)
    tris = np.tile(np.asarray(base.triangles),(count,1)) + np.repeat(np.arange(count,dtype=np.int32)*8,12)[:,None]
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(points),o3d.utility.Vector3iVector(tris.astype(np.int32)))
    mesh.vertex_colors = o3d.utility.Vector3dVector(np.tile(np.asarray(base.vertex_colors),(count,1)))
    mesh.vertex_normals = o3d.utility.Vector3dVector(np.tile(np.asarray(base.vertex_normals),(count,1)))
    mesh.triangle_normals = o3d.utility.Vector3dVector(np.tile(np.asarray(base.triangle_normals),(count,1)))
    mesh.triangle_uvs = o3d.utility.Vector2dVector(np.tile(np.asarray(base.triangle_uvs),(count,1)))
    mesh.triangle_material_ids = o3d.utility.IntVector(np.repeat(np.arange(count,dtype=np.int32),12))
    return mesh

def reference(mesh,labels,counts):
    out=[]
    for i in range(len(counts)):
        part=copy.deepcopy(mesh)
        part.remove_triangles_by_mask(labels!=i)
        part.remove_unreferenced_vertices()
        out.append(part)
    return out

mesh=boxes(8)
# Interleave triangles so contiguous source ranges cannot be assumed.
perm=np.random.default_rng(42).permutation(len(mesh.triangles))
for name,wrapper in [('triangles',o3d.utility.Vector3iVector),('triangle_normals',o3d.utility.Vector3dVector),('triangle_material_ids',o3d.utility.IntVector)]:
    setattr(mesh,name,wrapper(np.asarray(getattr(mesh,name))[perm].copy()))
mesh.triangle_uvs=o3d.utility.Vector2dVector(np.asarray(mesh.triangle_uvs).reshape(-1,3,2)[perm].reshape(-1,2).copy())
labels,counts,areas=mesh.cluster_connected_triangles()
labels,counts=np.asarray(labels),np.asarray(counts)
old=reference(mesh,labels,counts)
new=extract_components(mesh,labels,counts)
for i,(a,b) in enumerate(zip(old,new)):
    for attr in ('vertices','triangles','vertex_normals','vertex_colors','triangle_normals'):
        np.testing.assert_array_equal(np.asarray(getattr(a,attr)),np.asarray(getattr(b,attr)))
    ids=np.flatnonzero(labels==i)
    np.testing.assert_array_equal(np.asarray(b.triangle_uvs),np.asarray(mesh.triangle_uvs).reshape(-1,3,2)[ids].reshape(-1,2))
    np.testing.assert_array_equal(np.asarray(b.triangle_material_ids),np.asarray(mesh.triangle_material_ids)[ids])
assert extract_components(o3d.geometry.TriangleMesh(),[],[])==[]
tree=bpy.data.node_groups.new('Separate loose regression','SverchCustomTreeType')
try:
    node=tree.nodes.new('SvO3TriangleMeshSeparateNode')
    parts,nums,sizes,component_ids,source_faces=node.process_data([[mesh]])
    assert len(parts)==8 and nums==[[12]*8]
    np.testing.assert_allclose(sizes,[[6]*8])
    assert len(source_faces)==8
    for i, group in enumerate(source_faces):
        assert all(component_ids[0][j]==i for j in group)
    parts,nums,sizes,component_ids,source_faces=node.process_data([[mesh,mesh]])
    assert len(parts)==16 and min(component_ids[1])==8
    node.join=False
    parts,nums,sizes,component_ids,source_faces=node.process_data([[mesh,mesh]])
    assert len(parts)==2 and len(parts[0])==len(parts[1])==8
    assert component_ids[0]==component_ids[1] and len(source_faces)==2
    assert len(mesh.vertices)==64 and len(mesh.triangles)==96
finally:
    bpy.data.node_groups.remove(tree)

for count in (100,500):
    mesh=boxes(count)
    labels,counts,_=mesh.cluster_connected_triangles()
    labels,counts=np.asarray(labels),np.asarray(counts)
    timings=[]
    for fn in (reference,extract_components):
        samples=[]
        for _ in range(3):
            start=perf_counter()
            result=fn(mesh,labels,counts)
            samples.append((perf_counter()-start)*1000)
            assert len(result)==count
        timings.append(median(samples))
    print(f'SEPARATE BENCH {count} parts: old={timings[0]:.3f}ms new={timings[1]:.3f}ms speedup={timings[0]/timings[1]:.2f}x')
