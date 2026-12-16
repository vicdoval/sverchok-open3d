import bpy
import numpy as np
import open3d as o3d
from mathutils import Matrix

tree = bpy.data.node_groups.new('Registration CI', 'SverchCustomTreeType')
try:
    points = np.random.default_rng(42).uniform(-1, 1, (100, 3))
    source = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    expected = np.eye(4)
    expected[:3, 3] = [.03, -.02, .04]
    target = o3d.geometry.PointCloud(source).transform(expected)
    node = tree.nodes.new('SvO3PointCloudICPNode')
    matrices, aligned, fitness, rmse, pairs = node.process_data([[source], [target], [Matrix.Identity(4)], [.2], [40]])
    np.testing.assert_allclose(np.asarray(matrices[0]), expected, atol=1e-6)
    np.testing.assert_allclose(np.asarray(aligned[0].points), np.asarray(target.points), atol=1e-6)
    assert fitness[0] == 1 and rmse[0] < 1e-6 and len(pairs[0]) == len(points)
    np.testing.assert_array_equal(np.asarray(source.points), points)
    node = tree.nodes.new('SvO3PointCloudEvaluateRegistrationNode')
    fitness, rmse, pairs = node.process_data([[source], [target], [matrices[0]], [.01]])
    assert fitness[0] == 1 and rmse[0] < 1e-6
    fitness, rmse, pairs = node.process_data([[source], [target], [Matrix.Translation((10,0,0))], [.01]])
    assert fitness[0] == 0 and not pairs[0]
finally:
    bpy.data.node_groups.remove(tree)
