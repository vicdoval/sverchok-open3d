import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_draw_viewer import prepare_meshes

mesh = o3d.geometry.TriangleMesh.create_box()
mesh.paint_uniform_color([.2,.4,.6])
other = o3d.geometry.TriangleMesh.create_box().translate((3,0,0))
verts = np.asarray(mesh.vertices).copy()
tris = np.asarray(mesh.triangles).copy()
a,b = prepare_meshes([mesh,other],(.7,.5,.3,1),True,0,True)
np.testing.assert_array_equal(a[0],verts)
np.testing.assert_array_equal(a[1],tris)
np.testing.assert_allclose(a[2],np.tile([.2,.4,.6,1],(8,1)),atol=1e-6)
np.testing.assert_allclose(b[2],np.tile([.7,.5,.3,1],(8,1)),atol=1e-6)
assert a[3].shape==(18,2)
assert len(np.unique(a[3],axis=0))==18
sampled = prepare_meshes([mesh,other],(.7,.5,.3,1),False,5,True)
expected = np.concatenate((verts[tris],np.asarray(other.vertices)[np.asarray(other.triangles)]))
selected = np.arange(5)*24//5
actual = np.concatenate([v[t] for v,t,c,e in sampled])
np.testing.assert_array_equal(actual,expected[selected])
assert sum(len(t) for v,t,c,e in sampled)==5
for v,t,c,e in sampled:
    assert v.dtype==np.float32 and t.dtype==np.int32
    assert len(np.unique(t))==len(v)
np.testing.assert_array_equal(np.asarray(mesh.vertices),verts)
np.testing.assert_array_equal(np.asarray(mesh.triangles),tris)
assert prepare_meshes([o3d.geometry.TriangleMesh()],(1,1,1,1))==[]
tree = bpy.data.node_groups.new('Mesh draw CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3TriangleMeshDrawViewerNode')
    assert node.show_faces and not node.show_edges
    node.process()
finally:
    bpy.data.node_groups.remove(tree)
