"""CPU-side preview domains and independent full-resolution bake."""
import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_draw_viewer import build_mesh_preview,unique_triangle_edges
from sverchok_open3d.nodes.point_cloud.point_cloud_draw_viewer import build_cloud_preview
from sverchok_open3d.utils.draw_viewer import random_colors

tree=bpy.data.node_groups.new('Draw viewer UI and bake CI','SverchCustomTreeType')
tree.sv_process=False
baked=[]
try:
    box=o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.paint_uniform_color([.2,.4,.6])
    mesh=tree.nodes.new('SvO3TriangleMeshDrawViewerNode')
    mesh.show_verts=mesh.show_edges=mesh.show_faces=True
    mesh.faces_use_vertex_color=mesh.edges_use_vertex_color=True
    mesh.max_triangles=0
    mesh.max_vertices=0
    mesh.max_edges=0
    geom=build_mesh_preview([box],mesh.create_config())
    assert geom.faces.idx.shape==(12,3)
    assert geom.points.pos.shape==(32,3)
    assert geom.lines.pos.shape==(72,3)
    np.testing.assert_allclose(geom.faces.color,np.tile([.2,.4,.6,1],(8,1)),atol=1e-6)
    for shade in ('flat','facet','smooth','normals'):
        mesh.shade_mode=shade
        g=build_mesh_preview([box],mesh.create_config())
        assert np.isfinite(g.faces.nrm).all()
        if shade=='smooth':
            assert np.any(g.faces.nrm)
    mesh.faces_use_vertex_color=mesh.edges_use_vertex_color=False
    mesh.color_per_face=mesh.color_per_edge=True
    faces=np.column_stack((np.linspace(0,1,12),np.zeros((12,2)),np.ones(12)))
    edges=np.column_stack((np.zeros(18),np.linspace(0,1,18),np.zeros(18),np.ones(18)))
    g=build_mesh_preview([box],mesh.create_config(),face_groups=[faces],edge_groups=[edges])
    np.testing.assert_allclose(g.faces.color,np.repeat(faces,3,axis=0),atol=1e-6)
    np.testing.assert_allclose(g.lines.color,np.repeat(edges,4,axis=0),atol=1e-6)
    mesh.max_triangles=4
    mesh.max_edges=0
    g=build_mesh_preview([box],mesh.create_config(),face_groups=[faces],edge_groups=[edges])
    np.testing.assert_allclose(g.faces.color,np.repeat(faces[[0,3,6,9]],3,axis=0),atol=1e-6)
    full=random_colors(0,8,42,True)
    np.testing.assert_array_equal(random_colors(0,8,42,True,np.array([2,5])),full[[2,5]])
    mesh.show_faces=mesh.show_edges=False
    g=build_mesh_preview([box],mesh.create_config())
    assert g.faces is None and g.lines is None and g.points is not None
    source=tree.nodes.new('SvO3TriangleMeshInNode')
    tree.links.new(source.outputs[0],mesh.inputs[0])
    source.outputs[0].sv_set([box])
    prepare_input_data([source.outputs[0]],[mesh.inputs[0]])
    baked+=mesh.bake()
    assert len(baked[0].data.polygons)==12 and baked[0].data.uv_layers.get('UVMap') is not None
    assert baked[0].data.get('sv_o3d_triangle_mesh_owner') is None
    pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0.,0.,0.],[1.,0.,0.],[2.,0.,0.]]))
    pc.colors=o3d.utility.Vector3dVector([[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
    pc.normals=o3d.utility.Vector3dVector([[0.,0.,1.]]*3)
    points=tree.nodes.new('SvO3PointCloudDrawViewerNode')
    points.show_normals=True
    points.max_points=2
    g=build_cloud_preview([pc],points.create_config())
    assert g.points.pos.shape==(8,3) and g.lines.pos.shape==(12,3)
    source=tree.nodes.new('SvO3PointCloudInNode')
    tree.links.new(source.outputs[0],points.inputs[0])
    source.outputs[0].sv_set([pc])
    prepare_input_data([source.outputs[0]],[points.inputs[0]])
    baked+=points.bake()
    assert baked[1].type=='POINTCLOUD' and len(baked[1].data.points)==3
    assert baked[1].data.get('sv_o3d_pointcloud_owner') is None
    tree.nodes.remove(mesh)
    tree.nodes.remove(points)
    assert all(o.name in bpy.data.objects for o in baked)
finally:
    bpy.data.node_groups.remove(tree)
    for obj in baked:
        data=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if not data.users:
            (bpy.data.pointclouds if isinstance(data,bpy.types.PointCloud) else bpy.data.meshes).remove(data)
