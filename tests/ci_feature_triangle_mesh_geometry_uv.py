import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Triangle Mesh geometry UV CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.compute_vertex_normals()
    box.paint_uniform_color([0.1, 0.2, 0.3])
    box.triangle_material_ids = o3d.utility.IntVector([0]*12)
    box.textures = [o3d.geometry.Image(np.zeros((4,4,3), dtype=np.uint8))]
    verts = np.asarray(box.vertices).copy()
    faces = np.asarray(box.triangles).copy()
    uv = np.asarray(box.triangle_uvs).copy()
    node = tree.nodes.new('SvO3TriangleMeshUVAtlasNode')
    meshes, stretch, charts, partitions = node.process_data([[box], [128], [1.], [1/6], [1]])
    atlas = meshes[0]
    assert atlas.has_triangle_uvs() and charts[0] > 0 and partitions[0] > 0
    assert np.isfinite(stretch[0]) and np.isfinite(np.asarray(atlas.triangle_uvs)).all()
    np.testing.assert_array_equal(np.asarray(atlas.vertices), verts)
    np.testing.assert_array_equal(np.asarray(atlas.triangles), faces)
    np.testing.assert_array_equal(np.asarray(atlas.vertex_colors), np.asarray(box.vertex_colors))
    np.testing.assert_array_equal(np.asarray(atlas.vertex_normals), np.asarray(box.vertex_normals))
    np.testing.assert_array_equal(np.asarray(atlas.triangle_material_ids), np.asarray(box.triangle_material_ids))
    np.testing.assert_array_equal(np.asarray(atlas.textures[0]), np.asarray(box.textures[0]))
    node = tree.nodes.new('SvO3TriangleMeshExtrudeNode')
    triangle = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector([[1,0,0],[2,0,0],[1,1,0]]),
                                        o3d.utility.Vector3iVector([[0,1,2]]))
    extruded = node.process_data([[triangle], [(0,0,1)], [2], [90], [8], [0]])[0]
    np.testing.assert_allclose(np.asarray(extruded.vertices)[:,2].max(), 2)
    assert len(extruded.triangles) > 2
    node.mode = 'ROTATION'
    rotated = node.process_data([[triangle], [(0,0,1)], [1], [90], [8], [1]])[0]
    assert len(rotated.triangles) > 2
    np.testing.assert_allclose(np.asarray(rotated.vertices)[:,2].max(), 1, atol=1e-6)
    node = tree.nodes.new('SvO3TriangleMeshBoundingBoxNode')
    v, e, c, size, matrices, volume = node.process_data([[box]])
    assert len(v[0]) == 8 and len(e[0]) == 12
    np.testing.assert_allclose(c[0], [[.5,.5,.5]])
    np.testing.assert_allclose(size[0], [[1,1,1]])
    np.testing.assert_allclose(volume, [1])
    node.mode = 'MINIMAL'
    np.testing.assert_allclose(node.process_data([[box]])[-1], [1], atol=1e-6)
    node = tree.nodes.new('SvO3TriangleMeshCropNode')
    meshes, ids = node.process_data([[box,box], [(0,.5,.5),(10,10,10)], [(.2,2,2),(1,1,1)], [(0,0,0)]*2])
    assert len(ids[0]) == 2 and ids[1] == [] and not len(meshes[1].triangles)
    np.testing.assert_allclose(np.asarray(meshes[0].vertices)[np.asarray(meshes[0].triangles)], verts[faces[ids[0]]])
    np.testing.assert_allclose(np.asarray(meshes[0].triangle_uvs), uv.reshape(-1,3,2)[ids[0]].reshape(-1,2))
    assert meshes[0].has_vertex_colors() and meshes[0].has_triangle_material_ids() and len(meshes[0].textures)
    node.mode = 'OBB'
    meshes, ids = node.process_data([[box], [(.5,.5,.5)], [(3,3,3)], [(0,0,45)]])
    assert len(ids[0]) == 12
    np.testing.assert_array_equal(np.asarray(box.vertices), verts)
    np.testing.assert_array_equal(np.asarray(box.triangles), faces)
    np.testing.assert_array_equal(np.asarray(box.triangle_uvs), uv)
finally:
    bpy.data.node_groups.remove(tree)
