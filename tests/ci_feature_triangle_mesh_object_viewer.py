import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Native triangle viewer CI','SverchCustomTreeType')
try:
    viewer = tree.nodes.new('SvO3TriangleMeshObjectViewerNode')
    mesh = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    mesh.compute_vertex_normals()
    mesh.compute_triangle_normals()
    mesh.paint_uniform_color([.2,.4,.6])
    mesh.triangle_material_ids = o3d.utility.IntVector([0,2]*6)
    source = tree.nodes.new('SvO3TriangleMeshInNode')
    tree.links.new(source.outputs[0],viewer.inputs[0])
    source.outputs[0].sv_set([mesh])
    prepare_input_data([source.outputs[0]],[viewer.inputs[0]])
    viewer.process()
    obj, = viewer.owned_objects()
    data = obj.data
    assert len(data.vertices)==8 and len(data.polygons)==12 and len(data.edges)==18
    vertices = np.empty(24,dtype=np.float32)
    data.vertices.foreach_get('co',vertices)
    np.testing.assert_array_equal(vertices.reshape(-1,3),np.asarray(mesh.vertices))
    tris = np.empty(36,dtype=np.int32)
    data.loops.foreach_get('vertex_index',tris)
    np.testing.assert_array_equal(tris.reshape(-1,3),np.asarray(mesh.triangles))
    uv = np.empty(72,dtype=np.float32)
    data.uv_layers['UVMap'].uv.foreach_get('vector',uv)
    np.testing.assert_allclose(uv.reshape(-1,2),np.asarray(mesh.triangle_uvs))
    colors = np.empty(32,dtype=np.float32)
    data.color_attributes['Color'].data.foreach_get('color',colors)
    np.testing.assert_allclose(colors.reshape(-1,4),np.tile([.2,.4,.6,1],(8,1)),atol=1e-6)
    assert data.attributes.get('normal_o3d') is not None
    ids = np.empty(12,dtype=np.int32)
    data.attributes['material_id_o3d'].data.foreach_get('value',ids)
    np.testing.assert_array_equal(ids,[0,2]*6)
    moved = o3d.geometry.TriangleMesh(mesh).translate((1,2,3))
    assert viewer.sync_meshes([moved],bpy.context)[0]==obj and obj.data==data
    data.vertices.foreach_get('co',vertices)
    np.testing.assert_allclose(vertices.reshape(-1,3),np.asarray(moved.vertices))
    reordered = o3d.geometry.TriangleMesh(mesh)
    reordered.triangles = o3d.utility.Vector3iVector(np.asarray(mesh.triangles)[::-1].copy())
    viewer.sync_meshes([reordered],bpy.context)
    assert viewer.owned_objects()[0]==obj
    obj.data.loops.foreach_get('vertex_index',tris)
    np.testing.assert_array_equal(tris.reshape(-1,3),np.asarray(reordered.triangles))
    viewer.sync_meshes([o3d.geometry.TriangleMesh.create_sphere(resolution=5),mesh],bpy.context)
    assert len(viewer.owned_objects())==2
    assert obj.data.color_attributes.get('Color') is None
    viewer.sync_meshes([o3d.geometry.TriangleMesh()],bpy.context)
    assert len(viewer.owned_objects())==1 and not len(obj.data.vertices)
    viewer.show_viewport(False)
    assert obj.hide_viewport
    viewer.sync_meshes([],bpy.context)
    assert not viewer.owned_objects()
finally:
    bpy.data.node_groups.remove(tree)
