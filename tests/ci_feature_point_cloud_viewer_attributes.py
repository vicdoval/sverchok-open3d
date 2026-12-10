import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.point_cloud_viewer import match_values
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import prepare_points

def cloud(n):
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.arange(n*3,dtype=float).reshape(-1,3)))
    c.colors = o3d.utility.Vector3dVector(np.tile([.1,.2,.3],(n,1)))
    return c

tree = bpy.data.node_groups.new('Viewer attributes CI','SverchCustomTreeType')
try:
    viewer = tree.nodes.new('SvO3PointCloudObjectViewerNode')
    c = cloud(4)
    override = [[1,0,0,.5],[0,1,0,1]]
    obj,other = viewer.sync_clouds([c,cloud(2)],bpy.context,[[.1,.2]], [override])
    for ob,n in [(obj,4),(other,2)]:
        r = np.empty(n,dtype=np.float32)
        ob.data.attributes['radius'].data.foreach_get('value',r)
        np.testing.assert_allclose(r,[.1]+[.2]*(n-1))
        cols = np.empty(n*4,dtype=np.float32)
        ob.data.attributes['Color'].data.foreach_get('color',cols)
        np.testing.assert_allclose(cols.reshape(-1,4),[override[0]]+[override[1]]*(n-1))
    viewer.sync_clouds([c],bpy.context)
    cols = np.empty(16,dtype=np.float32)
    obj.data.attributes['Color'].data.foreach_get('color',cols)
    np.testing.assert_allclose(cols.reshape(-1,4),np.tile([.1,.2,.3,1],(4,1)),atol=1e-6)
    pts,cols = prepare_points([c,cloud(2)],(1,1,1),True,3,[override])
    np.testing.assert_array_equal(pts,[[0,1,2],[6,7,8],[0,1,2]])
    np.testing.assert_allclose(cols,[override[0],override[1],override[0]])
    pts,cols = prepare_points([c],(1,1,1),True,0,[[[.25,.5,.75]]])
    np.testing.assert_allclose(cols,np.tile([.25,.5,.75,1],(4,1)))
    np.testing.assert_allclose(match_values([1,2],4),[1,2,2,2])
    try:
        viewer.sync_clouds([c],bpy.context,[[-1]])
    except ValueError:
        pass
    else:
        raise AssertionError('Negative radius accepted')
    np.testing.assert_allclose(np.asarray(c.colors),np.tile([.1,.2,.3],(4,1)))
finally:
    bpy.data.node_groups.remove(tree)
