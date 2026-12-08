import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_global_registration import prepare_cloud

tree = bpy.data.node_groups.new('Global registration CI','SverchCustomTreeType')
try:
    rng = np.random.default_rng(42)
    points = rng.uniform(-1,1,(600,3)) * [1,.7,.4]
    source = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    expected = np.eye(4)
    expected[:3,3] = [.6,-.4,.8]
    target = o3d.geometry.PointCloud(source).transform(expected)
    sampled,feature = prepare_cloud(source,.15)
    assert feature.data.shape == (33,len(sampled.points))
    assert sampled.has_normals() and not source.has_normals()
    node = tree.nodes.new('SvO3PointCloudGlobalRegistrationNode')
    node.iterations = 20000
    for method in ('RANSAC','FGR'):
        o3d.utility.random.seed(42)
        node.method = method
        matrix,aligned,fitness,rmse,pairs = node.process_data([[source],[target],[.15],[1.5]])
        assert np.isfinite(np.asarray(matrix[0])).all()
        assert fitness[0] > .95 and rmse[0] < .05
        np.testing.assert_allclose(np.asarray(matrix[0]),expected,atol=.05)
        assert all(0 <= a < len(points) and 0 <= b < len(points) for a,b in pairs[0])
    np.testing.assert_array_equal(np.asarray(source.points),points)
    assert not source.has_normals() and not target.has_normals()
finally:
    bpy.data.node_groups.remove(tree)
