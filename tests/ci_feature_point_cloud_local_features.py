import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_local_features import local_features

def cloud(pts):
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(pts,dtype=float).reshape(-1,3)))

tree = bpy.data.node_groups.new('Local feature CI','SverchCustomTreeType')
try:
    pts = np.array([[x,y,0] for x in range(-2,3) for y in range(-2,3)],dtype=float)
    c = cloud(pts)
    node = tree.nodes.new('SvO3PointCloudLocalFeaturesNode')
    node.output_numpy = True
    node.batch_size = 3
    ok,ev,n,l,p,s,v,r = node.process_data([[c],[25]])
    assert ok[0].all()
    np.testing.assert_allclose(ev[0],np.tile([2.,2.,0.],(25,1)),atol=1e-12)
    np.testing.assert_allclose(n[0],np.tile([0,0,1.],(25,1)),atol=1e-12)
    np.testing.assert_allclose(p[0],1)
    np.testing.assert_allclose([l[0],s[0],v[0],r[0]],0,atol=1e-12)
    line = cloud([[x,0,0] for x in range(7)])
    a = local_features(line,7,2)
    assert not a[0].any()
    np.testing.assert_allclose(a[3],1)
    np.testing.assert_allclose(a[2],0)
    identical = local_features(cloud([[0,0,0]]*5),5,2)
    assert all(not np.any(x) for x in identical)
    rng = np.random.default_rng(42)
    points = rng.normal(size=(80,3))
    c = cloud(points)
    results = local_features(c,12,7)
    for i,point in enumerate(points):
        ids = np.argsort(np.linalg.norm(points-point,axis=1))[:12]
        values = np.linalg.eigvalsh(np.cov(points[ids].T,bias=True))[::-1]
        np.testing.assert_allclose(results[1][i],values,atol=1e-12)
    np.testing.assert_allclose(results[3]+results[4]+results[5],1,atol=1e-12)
    np.testing.assert_array_equal(np.asarray(c.points),points)
    empty = local_features(cloud([]),10,1)
    assert empty[1].shape == (0,3)
    small = local_features(cloud([[0,0,0],[1,0,0]]),10,1)
    assert not small[0].any()
finally:
    bpy.data.node_groups.remove(tree)
