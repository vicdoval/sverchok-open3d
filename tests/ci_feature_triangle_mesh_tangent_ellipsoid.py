import bpy
import numpy as np
import open3d as o3d

def guarded(fn):
    try:
        fn()
    except RuntimeError as err:
        assert 'requires an Open3D build' in str(err)
    else:
        raise AssertionError('Expected native capability guard')

tree = bpy.data.node_groups.new('Tangent ellipsoid CI','SverchCustomTreeType')
try:
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0]]),
                                      o3d.utility.Vector3iVector([[0,1,2]]))
    mesh.triangle_uvs = o3d.utility.Vector2dVector([[0,0],[1,0],[0,1]])
    tangent = tree.nodes.new('SvO3TriangleMeshTangentSpaceNode')
    if hasattr(o3d.t.geometry.TriangleMesh,'compute_tangent_space'):
        t,b,n,s = tangent.process_data([[mesh]])
        np.testing.assert_allclose(np.asarray(t[0]),np.tile([1,0,0],(3,1)),atol=1e-5)
        np.testing.assert_allclose(np.asarray(n[0]),np.tile([0,0,1],(3,1)),atol=1e-5)
        np.testing.assert_allclose(np.abs(s[0]),1)
        np.testing.assert_allclose(np.asarray(b[0]),np.cross(n[0],t[0])*np.asarray(s[0])[:,None])
    else:
        guarded(lambda:tangent.process_data([[mesh]]))
    node = tree.nodes.new('SvO3TriangleMeshNormalMapTransformNode')
    normal = o3d.geometry.Image(np.tile(np.array([128,128,255],dtype=np.uint8),(16,16,1)))
    if hasattr(o3d.t.geometry.TriangleMesh,'transform_normal_map') and hasattr(o3d.t.geometry.TriangleMesh,'compute_tangent_space'):
        images,pixels = node.process_data([[mesh],[normal]])
        assert pixels[0].shape == (16,16,3) and pixels[0].dtype == np.uint8
        assert pixels[0][12,3,2]>240
    else:
        guarded(lambda:node.process_data([[mesh],[normal]]))
    assert not mesh.has_vertex_normals()
    box = o3d.geometry.TriangleMesh.create_box(2,4,6)
    node = tree.nodes.new('SvO3TriangleMeshBoundingEllipsoidNode')
    if hasattr(o3d.geometry.TriangleMesh,'get_oriented_bounding_ellipsoid'):
        meshes,c,r,m,v = node.process_data([[box]])
        assert meshes[0].is_watertight()
        np.testing.assert_allclose(c[0],[[1,2,3]],atol=.02)
        np.testing.assert_allclose(v[0],4*np.pi/3*np.prod(r[0]),rtol=1e-6)
        transform = np.asarray(m[0])
        local = (np.asarray(box.vertices)-transform[:3,3])@transform[:3,:3]
        assert np.max(np.sum((local/np.asarray(r[0]))**2,axis=1))<1.02
    else:
        guarded(lambda:node.process_data([[box]]))
finally:
    bpy.data.node_groups.remove(tree)
