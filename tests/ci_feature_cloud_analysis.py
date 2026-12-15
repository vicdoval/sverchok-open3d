import bpy
import numpy as np
import open3d as o3d

def cloud(points):
    c = o3d.geometry.PointCloud()
    c.points = o3d.utility.Vector3dVector(np.asarray(points, dtype=float).reshape(-1, 3))
    return c

tree = bpy.data.node_groups.new('Cloud analysis CI', 'SverchCustomTreeType')
try:
    c = cloud([[0,0,0],[.01,0,0],[0,.01,0],[3,0,0],[3.01,0,0],[3,.01,0],[9,9,9]])
    n = tree.nodes.new('SvO3PointCloudDBSCANNode')
    labels, clusters, noise = n.process_data([[c],[.05],[3]])
    assert sorted(len(x.points) for x in clusters[0]) == [3,3]
    assert labels[0][-1] == -1 and len(noise[0].points) == 1
    n = tree.nodes.new('SvO3PointCloudSegmentPlaneNode')
    c = cloud([[x,y,0] for x in range(4) for y in range(4)]+[[0,0,2]])
    model, ids, inliers, outliers, matrices = n.process_data([[c],[.001],[1000],[0],[1],[3]])
    assert len(matrices)==len(matrices[0])==1
    assert len(ids[0][0]) == 16 and len(outliers[0].points) == 1
    np.testing.assert_allclose(np.abs(model[0][0]), [0,0,1,0], atol=1e-6)
    n = tree.nodes.new('SvO3PointCloudDistanceNode')
    np.testing.assert_allclose(n.process_data([[cloud([[0,0,0],[2,0,0]])],[cloud([[1,0,0]])]])[0], [1,1])
finally:
    bpy.data.node_groups.remove(tree)
