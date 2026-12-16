import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Triangle Mesh expansion CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.compute_vertex_normals()
    box.paint_uniform_color([0.1, 0.2, 0.3])
    verts, faces = np.asarray(box.vertices).copy(), np.asarray(box.triangles).copy()
    uv = np.asarray(box.triangle_uvs).copy()
    node = tree.nodes.new('SvO3TriangleMeshConvexHullNode')
    hulls, ids = node.process_data([[box]])
    assert hulls[0].is_watertight()
    np.testing.assert_allclose(hulls[0].get_volume(), 1)
    np.testing.assert_allclose(np.asarray(hulls[0].vertices), verts[ids[0]])
    np.testing.assert_allclose(np.asarray(hulls[0].vertex_colors), np.asarray(box.vertex_colors)[ids[0]])
    node = tree.nodes.new('SvO3TriangleMeshCompareNode')
    chamfer, hausdorff, fscore = node.process_data([[box], [box], [500], [.01]])
    np.testing.assert_allclose([chamfer[0], hausdorff[0], fscore[0]], [0, 0, 100], atol=1e-4)
    shifted = o3d.geometry.TriangleMesh(box).translate((3, 0, 0))
    c, h, f = node.process_data([[box], [shifted], [500], [.01]])
    assert c[0] >= 3.99 and h[0] >= 1.99 and f[0] == 0
    node = tree.nodes.new('SvO3TriangleMeshPartitionNode')
    parts, labels, counts = node.process_data([[box, o3d.geometry.TriangleMesh()], [4, 4]])
    assert sum(counts[0]) == len(faces) and max(counts[0]) <= 4
    assert parts[1] == labels[1] == counts[1] == []
    for i, part in enumerate(parts[0]):
        selected = np.asarray(labels[0]) == i
        np.testing.assert_allclose(np.asarray(part.vertices)[np.asarray(part.triangles)], verts[faces[selected]])
        np.testing.assert_allclose(np.asarray(part.triangle_uvs), uv.reshape(-1, 3, 2)[selected].reshape(-1, 2))
        assert part.has_vertex_colors() and part.has_vertex_normals()
    node = tree.nodes.new('SvO3TriangleMeshAdjacencyNode')
    triangle = o3d.geometry.TriangleMesh(
        o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0],[5,5,5]]),
        o3d.utility.Vector3iVector([[0,1,2]]))
    neighbors, degree = node.process_data([[triangle]])
    assert neighbors == [[[1,2],[0,2],[0,1],[]]]
    assert degree == [[2,2,2,0]]
    assert not triangle.has_adjacency_list()
    np.testing.assert_array_equal(np.asarray(box.vertices), verts)
    np.testing.assert_array_equal(np.asarray(box.triangles), faces)
    np.testing.assert_array_equal(np.asarray(box.triangle_uvs), uv)
finally:
    bpy.data.node_groups.remove(tree)
