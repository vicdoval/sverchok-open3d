import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Mesh analysis CI', 'SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3MeshAnalysisNode')
    box = o3d.geometry.TriangleMesh.create_box()
    v = np.asarray(box.vertices).copy()
    f = np.asarray(box.triangles).copy()
    a, vol, closed, em, vm, orient, intersect, boundary, nonmanifold, euler, nmv, bm, nmm, pairs, im = node.process_data([[box]])
    np.testing.assert_allclose([a[0], vol[0]], [6, 1])
    assert closed == em == vm == orient == [True]
    assert intersect == [False] and boundary == nonmanifold == [[]] and euler == [2]
    assert nmv == pairs == [[]]
    assert bm == nmm == [[False]*8] and im == [[False]*12]
    triangle = o3d.geometry.TriangleMesh(
        o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0]]),
        o3d.utility.Vector3iVector([[0,1,2]]))
    result = node.process_data([[triangle]])
    assert result[0] == [.5] and np.isnan(result[1][0]) and result[2] == [False]
    assert len(result[7][0]) == 3 and result[9] == [1]
    assert result[11] == [[True]*3]
    # Two triangles touching at one vertex are not vertex manifold.
    bow = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]]),o3d.utility.Vector3iVector([[0,1,2],[0,3,4]]))
    info = node.process_data([[bow]])
    assert info[10] == [[0]] and info[12] == [[True,False,False,False,False]]
    np.testing.assert_array_equal(np.asarray(box.vertices), v)
    np.testing.assert_array_equal(np.asarray(box.triangles), f)
finally:
    bpy.data.node_groups.remove(tree)
