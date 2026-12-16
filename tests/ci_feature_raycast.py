import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Raycast CI', 'SverchCustomTreeType')
try:
    mesh = o3d.geometry.TriangleMesh.create_box()
    node = tree.nodes.new('SvO3MeshSpatialQueryNode')
    points = [[0.5, 0.5, 0.5], [2, 0.5, 0.5]]
    for mode, expected in [('DISTANCE', [0.5, 1]), ('SIGNED', [-0.5, 1]), ('OCCUPANCY', [1, 0])]:
        node.mode = mode
        np.testing.assert_allclose(node.process_data([[mesh], [points]])[0][0], expected)
    node.mode = 'CLOSEST'
    result = node.process_data([[mesh], [[[2, .5, .5]]]])
    np.testing.assert_allclose(result[1][0], [[1, .5, .5]])
    node = tree.nodes.new('SvO3MeshRaycastNode')
    hit, pos, distance, ids, normals, uv, mesh_ids = node.process_data([[mesh], [[[-1,.5,.5],[-1,2,2]]], [[[1,0,0]]]])
    assert hit == [[True, False]]
    np.testing.assert_allclose(pos[0][0], [0,.5,.5], atol=1e-6)
    np.testing.assert_allclose(distance[0][0], 1, atol=1e-6)
    assert np.isinf(distance[0][1])
    assert ids[0][1] == -1
    assert mesh_ids == [[0, -1]]
finally:
    bpy.data.node_groups.remove(tree)
