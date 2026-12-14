import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.viewer_conventions import viewer_color
tree=bpy.data.node_groups.new('Viewer conventions','SverchCustomTreeType')
tree.sv_process=False
created=[]
try:
    for kind,method,source in (
        ('SvO3PointCloudObjectViewerNode','sync_clouds',o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0.,0.,0.],[1.,0.,0.]]))),
        ('SvO3TriangleMeshObjectViewerNode','sync_meshes',o3d.geometry.TriangleMesh.create_box())):
        node=tree.nodes.new(kind)
        base=node.object_name
        assert node.use_custom_color
        np.testing.assert_allclose(node.color,viewer_color(),atol=1e-6) if kind.endswith('TriangleMeshObjectViewerNode') else None
        a,b=getattr(node,method)([source,source],bpy.context)
        created.extend([a,b])
        assert a.name==base and b.name==base+'.001'
        other=tree.nodes.new(kind)
        other.sv_copy(node)
        assert other.object_name!=base and other.owner!=node.owner
        c,=getattr(other,method)([source],bpy.context)
        created.append(c)
        assert c!=a and c.name==other.object_name
        tree.nodes.remove(node)
        assert a.name in bpy.data.objects and b.name in bpy.data.objects
        tree.nodes.remove(other)
        assert c.name in bpy.data.objects
finally:
    bpy.data.node_groups.remove(tree)
    for obj in created:
        data=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if not data.users:
            (bpy.data.pointclouds if isinstance(data,bpy.types.PointCloud) else bpy.data.meshes).remove(data)
