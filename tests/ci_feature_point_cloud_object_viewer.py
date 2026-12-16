import bpy
import numpy as np
import open3d as o3d

def cloud(n):
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.arange(n*3,dtype=float).reshape(-1,3)))
    c.colors = o3d.utility.Vector3dVector(np.tile([.2,.4,.6],(n,1)))
    c.normals = o3d.utility.Vector3dVector(np.tile([0,0,1.],(n,1)))
    return c

tree = bpy.data.node_groups.new('Native point viewer CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3PointCloudObjectViewerNode')
    node.radius = .125
    c = cloud(12)
    obj, = node.sync_clouds([c],bpy.context)
    assert obj.type == 'POINTCLOUD' and len(obj.data.points)==12
    data = obj.data
    p = np.empty(36,dtype=np.float32)
    data.attributes['position'].data.foreach_get('vector',p)
    np.testing.assert_array_equal(p,np.arange(36))
    r = np.empty(12,dtype=np.float32)
    data.attributes['radius'].data.foreach_get('value',r)
    np.testing.assert_allclose(r,.125)
    colors = np.empty(48,dtype=np.float32)
    data.attributes['Color'].data.foreach_get('color',colors)
    np.testing.assert_allclose(colors.reshape(-1,4),np.tile([.2,.4,.6,1],(12,1)),atol=1e-6)
    assert data.attributes.get('normal_o3d') is not None
    assert node.sync_clouds([c],bpy.context)[0] == obj
    assert obj.data == data
    assert node.sync_clouds([cloud(23)],bpy.context)[0] == obj
    assert len(obj.data.points)==23
    node.sync_clouds([cloud(2),cloud(5)],bpy.context)
    assert len(node.owned_objects())==2
    node.sync_clouds([cloud(0)],bpy.context)
    assert len(node.owned_objects())==1 and len(obj.data.points)==0
    node.show_viewport(False)
    assert obj.hide_viewport
    node.sync_clouds([],bpy.context)
    assert not node.owned_objects()
finally:
    bpy.data.node_groups.remove(tree)
