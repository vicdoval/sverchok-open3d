import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import prepare_points, flatten_clouds, _active

def cloud(points,colors=None):
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points,dtype=float).reshape(-1,3)))
    if colors is not None:
        c.colors = o3d.utility.Vector3dVector(np.asarray(colors,dtype=float))
    return c

tree = bpy.data.node_groups.new('Draw point viewer CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3PointCloudDrawViewerNode')
    a = cloud([[0,0,0],[1,0,0],[2,0,0]],[[1,0,0],[0,1,0],[0,0,1]])
    b = cloud([[3,0,0],[4,0,0],[5,0,0]])
    pts,cols = prepare_points(flatten_clouds([[a],b]),(.5,.4,.3),True,3)
    np.testing.assert_array_equal(pts,[[0,0,0],[2,0,0],[4,0,0]])
    np.testing.assert_allclose(cols,[[1,0,0,1],[0,0,1,1],[.5,.4,.3,1]])
    pts,cols = prepare_points([a,b],(.5,.4,.3),False,0)
    assert pts.shape == (6,3) and pts.dtype == np.float32
    np.testing.assert_allclose(cols,np.tile([.5,.4,.3,1],(6,1)))
    assert prepare_points([], (1,1,1))[0].shape == (0,3)
    pts,cols = prepare_points([cloud([[np.nan,0,0],[1,0,0]])],(1,1,1))
    np.testing.assert_array_equal(pts,[[1,0,0]])
    np.testing.assert_array_equal(np.asarray(a.points),[[0,0,0],[1,0,0],[2,0,0]])
    node.process()
    assert not _active
finally:
    bpy.data.node_groups.remove(tree)
