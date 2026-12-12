import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Viewer lifecycle CI','SverchCustomTreeType')
material = bpy.data.materials.new('Viewer lifecycle CI material')
external = None
try:
    viewer = tree.nodes.new('SvO3PointCloudObjectViewerNode')
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0],[1,0,0]]))
    obj, = viewer.sync_clouds([c],bpy.context)
    obj.data.materials.append(material)
    bigger = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[2,0,0]]))
    viewer.sync_clouds([bigger],bpy.context)
    assert obj.data.materials[0] == material
    # Shared pointcloud data must not be modified.
    old = obj.data
    external = bpy.data.objects.new('External point cloud user',old)
    shifted = o3d.geometry.PointCloud(bigger).translate((10,0,0))
    viewer.sync_clouds([shifted],bpy.context)
    assert external.data==old and obj.data!=old
    arr = np.empty(9,dtype=np.float32)
    old.attributes['position'].data.foreach_get('vector',arr)
    np.testing.assert_array_equal(arr.reshape(-1,3),np.asarray(bigger.points))
    assert obj.data.materials[0]==material
    before = len(bpy.data.pointclouds)
    try:
        viewer.sync_clouds([shifted,c],bpy.context,[[.1],[-1]])
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid radius accepted')
    assert len(viewer.owned_objects())==1 and len(bpy.data.pointclouds)==before
    bad = o3d.geometry.PointCloud(shifted)
    bad.normals = o3d.utility.Vector3dVector([[0,0,1],[0,0,1],[float('nan'),0,0]])
    try:
        viewer.sync_clouds([bad],bpy.context)
    except ValueError:
        pass
    else:
        raise AssertionError('Nonfinite normals accepted')
    viewer.sync_clouds([o3d.geometry.PointCloud()],bpy.context)
    assert obj.data.materials[0]==material
    mv = tree.nodes.new('SvO3TriangleMeshObjectViewerNode')
    box = o3d.geometry.TriangleMesh.create_box()
    mo, = mv.sync_meshes([box],bpy.context)
    original = mo.data
    invalid = o3d.geometry.TriangleMesh(box)
    invalid.vertex_colors = o3d.utility.Vector3dVector([[float('nan'),0,0]]*8)
    try:
        mv.sync_meshes([invalid],bpy.context)
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid mesh color accepted')
    assert mo.data==original and original.color_attributes.get('Color') is None
finally:
    bpy.data.node_groups.remove(tree)
    if external is not None:
        data = external.data
        bpy.data.objects.remove(external,do_unlink=True)
        if data.users==0:
            bpy.data.pointclouds.remove(data)
    bpy.data.materials.remove(material)
