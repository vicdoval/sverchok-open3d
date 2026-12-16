"""Exercise the actual export operator with linked sockets and file round trips."""
from pathlib import Path
from tempfile import TemporaryDirectory
import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Open3D export CI', 'SverchCustomTreeType')
tree.sv_process = False
try:
    node = tree.nodes.new('SvO3ExportNode')
    assert node.inputs['O3D Point Cloud'].hide_safe
    assert not node.inputs['O3D Triangle Mesh'].hide_safe
    folder = tree.nodes.new('SvFilePathNode')
    cloud_node = tree.nodes.new('SvO3PointCloudInNode')
    mesh_node = tree.nodes.new('SvO3TriangleMeshInNode')
    tree.links.new(folder.outputs[0],node.inputs['Folder Path'])
    coords = np.array([[0,0,0],[1,2,3],[2,4,6]],dtype=float)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(coords))
    cloud.paint_uniform_color([1,0,0])
    mesh = o3d.geometry.TriangleMesh.create_box()
    assert not node.write_ascii
    node.compressed = False

    def invoke(**kwargs):
        return bpy.ops.node.sv_export_open3d('EXEC_DEFAULT', **kwargs)

    def prepare():
        links = [l for s in node.inputs for l in s.links]
        prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])

    with TemporaryDirectory() as tmp:
        # The path deliberately has no trailing slash; include spaces.
        dest = Path(tmp)/'export folder'
        dest.mkdir()
        node.export_type = 'point_cloud'
        assert not node.inputs['O3D Point Cloud'].hide_safe
        assert node.inputs['O3D Triangle Mesh'].hide_safe
        tree.links.new(cloud_node.outputs[0],node.inputs['O3D Point Cloud'])
        folder.outputs[0].sv_set([[str(dest)]])
        cloud_node.outputs[0].sv_set([cloud,cloud])
        prepare()
        assert invoke(tree_name=tree.name,node_name=node.name)=={'FINISHED'}
        for i in range(2):
            read = o3d.io.read_point_cloud(str(dest/f'sv_point_cloud_{i:05d}.ply'))
            np.testing.assert_allclose(np.asarray(read.points),coords)
            np.testing.assert_allclose(np.asarray(read.colors),np.asarray(cloud.colors))
        node.export_type = 'triangle_mesh'
        assert node.inputs['O3D Point Cloud'].hide_safe
        assert not node.inputs['O3D Triangle Mesh'].hide_safe
        tree.links.new(mesh_node.outputs[0],node.inputs['O3D Triangle Mesh'])
        node.base_name = 'mesh test'
        node.write_triangle_uvs = False
        folder.outputs[0].sv_set([[str(dest)]])
        mesh_node.outputs[0].sv_set([mesh])
        prepare()
        assert invoke(tree_name=tree.name,node_name=node.name)=={'FINISHED'}
        read = o3d.io.read_triangle_mesh(str(dest/'mesh test_00000.obj'))
        assert len(read.triangles)==len(mesh.triangles)
        # Old scripts can still use their explicit legacy identifiers.
        assert invoke(idtree=tree.name,idname=node.name)=={'FINISHED'}
        assert invoke(tree_name=tree.name,node_name='missing')=={'CANCELLED'}
        folder.outputs[0].sv_set([[str(dest/'nonexistent')]])
        prepare()
        assert invoke(tree_name=tree.name,node_name=node.name)=={'CANCELLED'}
        # Force native writer failure: an existing directory at the output filename.
        node.base_name = 'blocked'
        (dest/'blocked_00000.obj').mkdir()
        folder.outputs[0].sv_set([[str(dest)]])
        prepare()
        assert invoke(tree_name=tree.name,node_name=node.name)=={'CANCELLED'}
finally:
    bpy.data.node_groups.remove(tree)
