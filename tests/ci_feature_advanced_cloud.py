import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Advanced cloud CI', 'SverchCustomTreeType')
try:
    points = np.array([[x,y,z] for x in (0.,1.) for y in (0.,1.) for z in (0.,1.)]+[[.5,.5,.5]])
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    node = tree.nodes.new('SvO3PointCloudConvexHullNode')
    hulls, ids = node.process_data([[cloud]])
    assert set(ids[0]) == set(range(8))
    np.testing.assert_allclose(hulls[0].get_volume(), 1)
    node = tree.nodes.new('SvO3PointCloudHiddenRemovalNode')
    visible, ids, hulls = node.process_data([[cloud], [[3,4,5]], [100.]])
    assert len(visible[0].points) == len(ids[0]) and len(ids[0]) > 0
    assert 8 not in ids[0]
    node = tree.nodes.new('SvO3PointCloudFarthestSamplingNode')
    sampled = node.process_data([[cloud],[2],[0]])[0]
    assert set(map(tuple,np.asarray(sampled.points))) == {(0.,0.,0.),(1.,1.,1.)}
    assert len(node.process_data([[cloud],[0],[0]])[0].points) == 0
    np.testing.assert_array_equal(np.asarray(cloud.points), points)
finally:
    bpy.data.node_groups.remove(tree)
