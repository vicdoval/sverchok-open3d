import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_density import point_density
from sverchok_open3d.utils.point_cloud_index import PointCloudSpatialIndex

def cloud(pts):
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(pts,dtype=float).reshape(-1,3)))

tree = bpy.data.node_groups.new('Density CI','SverchCustomTreeType')
try:
    pts = np.random.default_rng(42).normal(size=(80,3))
    c = cloud(pts)
    node = tree.nodes.new('SvO3PointCloudDensityNode')
    node.output_numpy = True
    node.batch_size = 7
    d,r,count,valid = node.process_data([[c],[8]])
    distances = np.linalg.norm(pts[:,None,:]-pts[None,:,:],axis=2)
    np.fill_diagonal(distances,np.inf)
    expected = np.sort(distances,axis=1)[:,7]
    np.testing.assert_allclose(r[0],expected,atol=1e-12)
    np.testing.assert_allclose(d[0],8/(np.pi*expected**2))
    assert valid[0].all() and (count[0]==8).all()
    node.dimension = '3'
    node.geometry_mode = 'INDEX'
    assert node.inputs[0].bl_idname == 'SvO3PointCloudIndexSocket'
    idx = PointCloudSpatialIndex(c)
    search = idx.search()
    d,r,count,valid = node.process_data([[idx],[8]])
    np.testing.assert_allclose(d[0],8/((4*np.pi/3)*expected**3))
    assert idx.search() is search
    for points,k,expected_count in [([],4,0),([[0,0,0]],4,0),([[0,0,0]]*5,2,2)]:
        d,r,count,valid = point_density(PointCloudSpatialIndex(cloud(points)),k,3,2)
        assert not valid.any() and np.isnan(d).all() and (count==expected_count).all()
    d,r,count,valid = point_density(PointCloudSpatialIndex(cloud([[0,0,0],[0,0,0],[2,0,0]])),10,2,2)
    assert (count==2).all() and valid.all()
    np.testing.assert_allclose(r,2)
    np.testing.assert_allclose(d,2/(4*np.pi))
    np.testing.assert_array_equal(np.asarray(c.points),pts)
finally:
    bpy.data.node_groups.remove(tree)
