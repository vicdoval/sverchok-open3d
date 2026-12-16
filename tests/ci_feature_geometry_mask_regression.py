import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.geometry_selection import selection_indices, selection_mask
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_mask import calc_full_mask

np.testing.assert_array_equal(selection_mask([1,0],4),[True,False,False,False])
np.testing.assert_array_equal(selection_mask([],4),[False]*4)
np.testing.assert_array_equal(selection_indices([-1,0,0],4),[3,0,0])
for values in ([4],[-5],[1.5],[np.nan]):
    try:
        selection_indices(values,4)
    except (ValueError,IndexError):
        pass
    else:
        raise AssertionError('Invalid indices accepted')
tree = bpy.data.node_groups.new('Geometry mask CI','SverchCustomTreeType')
try:
    pts = np.arange(12,dtype=float).reshape(-1,3)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    cloud.paint_uniform_color([.2,.3,.4])
    node = tree.nodes.new('SvO3PointCloudMaskNode')
    node.filter_method = 'MASK'
    for mask,ids in [([1,0,1,0],[0,2]),([False,True],[1,2,3]),([],[]),([True]*5,[0,1,2,3])]:
        out, = node.process_data([[cloud],[[]],[mask]])
        np.testing.assert_array_equal(np.asarray(out.points),pts[ids])
        if ids:
            assert out.has_colors()
    node.filter_method = 'INDEX'
    out, = node.process_data([[cloud],[[-1,0,0]],[[]]])
    np.testing.assert_array_equal(np.asarray(out.points),pts[[0,3]])
    np.testing.assert_array_equal(np.asarray(cloud.points),pts)
    mesh = o3d.geometry.TriangleMesh.create_box()
    node = tree.nodes.new('SvO3TriangleMeshMaskNode')
    node.method = 'TRIANGLES'
    node.filter_method = 'INDEX'
    for invert,count in [(False,0),(True,12)]:
        node.invert = invert
        out, = node.process_data([[mesh],[[]],[[]]])
        assert len(out.triangles)==count
    node.invert = False
    node.filter_method = 'MASK'
    out, = node.process_data([[mesh],[[]],[[1,0]]])
    assert len(out.triangles)==1
    np.testing.assert_array_equal(np.asarray(out.triangles),np.asarray(mesh.triangles)[:1])
    node.invert = True
    out, = node.process_data([[mesh],[[]],[[1,0]]])
    assert len(out.triangles)==11
    assert len(mesh.triangles)==12
finally:
    bpy.data.node_groups.remove(tree)
