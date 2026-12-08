import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene

tree = bpy.data.node_groups.new('All ray hits CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    other = o3d.geometry.TriangleMesh.create_box().translate((3,0,0))
    scene = make_combined_scene([box,other])
    node = tree.nodes.new('SvO3MeshRaycastAllNode')
    node.geometry_mode = 'SCENE'
    origins = [[-1,.4,.6],[5,.4,.6],[0,2,2]]
    directions = [[1,0,0],[-2,0,0],[1,0,0]]
    count, pos, dist, faces, meshes, uv = node.process_data([[scene],[origins],[directions]])
    assert count == [[4,4,0]]
    np.testing.assert_allclose(dist[0][0], [1,2,4,5], atol=1e-6)
    np.testing.assert_allclose(dist[0][1], [.5,1,2,2.5], atol=1e-6)
    assert meshes == [[[0,0,1,1],[1,1,0,0],[]]]
    np.testing.assert_allclose(np.asarray(pos[0][0])[:,0], [0,1,3,4], atol=1e-6)
    assert all(0 <= f < 12 for f in faces[0][0])
    assert dist[0][2] == pos[0][2] == []
    node.output_numpy = True
    result = node.process_data([[scene],[origins],[directions]])
    assert result[1][0][2].shape == (0,3)
    assert result[5][0][2].shape == (0,2)
    assert result[4][0][0].dtype.kind == 'i'
    # Count-only route, with actual output connection.
    sink = tree.nodes.new('NodeReroute')
    tree.links.new(node.outputs[0],sink.inputs[0])
    result = node.process_data([[scene],[origins],[directions]])
    np.testing.assert_array_equal(result[0][0],[4,4,0])
    assert result[1:] == [[[]]] * 5
finally:
    bpy.data.node_groups.remove(tree)
