import bpy
import numpy as np
import open3d as o3d
from mathutils import Matrix

tree = bpy.data.node_groups.new('Transform regression CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3Transform')
    node.method = 'MATRIX'
    points = np.array([[1e8+.125,0,0],[1e8+.25,2,0],[1e8+.5,0,1]])
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    normals = np.tile([1.,1.,0.],(3,1))/np.sqrt(2)
    cloud.normals = o3d.utility.Vector3dVector(normals)
    cloud.covariances = o3d.utility.Matrix3dVector(np.tile(np.eye(3),(3,1,1)))
    mesh = o3d.geometry.TriangleMesh.create_box()
    mesh.compute_vertex_normals()
    original = np.asarray(mesh.vertices).copy()
    mat = Matrix(((2,0,0,1),(0,1,0,0),(0,0,.5,0),(0,0,0,1)))
    a,b = node.process_data([[cloud,mesh],[mat,mat],[[],[]],[1,1],[[1],[1]]])
    expected = points*np.array([2,1,.5])+[1,0,0]
    np.testing.assert_array_equal(np.asarray(a.points),expected)
    want = normals*np.array([.5,1,2])
    want /= np.linalg.norm(want,axis=1,keepdims=True)
    np.testing.assert_allclose(np.asarray(a.normals),want)
    np.testing.assert_allclose(np.asarray(a.covariances),np.tile(np.diag([4,1,.25]),(3,1,1)))
    ref = o3d.geometry.TriangleMesh(mesh)
    ref.vertices = o3d.utility.Vector3dVector(original*[2,1,.5]+[1,0,0])
    ref.compute_vertex_normals()
    np.testing.assert_allclose(np.asarray(b.vertex_normals),np.asarray(ref.vertex_normals))
    np.testing.assert_array_equal(np.asarray(mesh.vertices),original)
    np.testing.assert_array_equal(np.asarray(cloud.points),points)
    np.testing.assert_array_equal(np.asarray(cloud.normals),normals)
    node.method = 'VECTOR'
    out, = node.process_data([[cloud],[[[1,0,0]]],[[]],[1],[[1]]])
    np.testing.assert_array_equal(np.asarray(out.normals),normals)
    out, = node.process_data([[cloud],[[[1,0,0]]],[[True,False,True]],[1],[[1]]])
    assert not out.has_normals() and not out.has_covariances()
    np.testing.assert_array_equal(np.asarray(out.points),points+[[1,0,0],[0,0,0],[1,0,0]])
    out, = node.process_data([[cloud],[[[1,0,0]]],[[False]],[1],[[1]]])
    assert out.has_normals() and out.has_covariances()
    np.testing.assert_array_equal(np.asarray(out.points),points)
    assert node.process_data([[],[],[],[],[]])==[]
    out, = node.process_data([[o3d.geometry.PointCloud()],[[[1,0,0]]],[[]],[1],[[1]]])
    assert not len(out.points)
finally:
    bpy.data.node_groups.remove(tree)
