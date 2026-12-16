import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import prepare_normal_lines

def cloud(points,normals=None):
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points,dtype=float).reshape(-1,3)))
    if normals is not None:
        c.normals = o3d.utility.Vector3dVector(np.asarray(normals,dtype=float).reshape(-1,3))
    return c

a = cloud([[0,0,0],[1,0,0],[2,0,0]],[[0,0,2],[0,0,0],[0,3,0]])
b = cloud([[3,0,0],[4,0,0]],[[np.nan,0,0],[-4,0,0]])
c = cloud([[5,0,0]])
expected = [[0,0,0],[0,0,.5],[2,0,0],[2,.5,0],[4,0,0],[3.5,0,0]]
lines = prepare_normal_lines([a,b,c],.5,0)
np.testing.assert_allclose(lines,expected)
assert lines.dtype==np.float32
np.testing.assert_allclose(prepare_normal_lines([a,b,c],.5,3),np.asarray(expected)[[0,1]])
np.testing.assert_allclose(np.asarray(a.normals),[[0,0,2],[0,0,0],[0,3,0]])
assert prepare_normal_lines([c],.5,0).shape==(0,3)
assert prepare_normal_lines([a],0,0).shape==(0,3)
tree = bpy.data.node_groups.new('Normal preview CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3PointCloudDrawViewerNode')
    assert node.show_points and not node.show_normals
    node.show_points = False
    node.show_normals = True
    node.process()
finally:
    bpy.data.node_groups.remove(tree)
