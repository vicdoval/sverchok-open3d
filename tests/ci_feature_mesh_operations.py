import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Mesh ops CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    v = np.asarray(box.vertices).copy()
    f = np.asarray(box.triangles).copy()
    n = tree.nodes.new('SvO3MeshClipPlaneNode')
    pos, neg = n.process_data([[box], [[0.5, 0, 0]], [[1, 0, 0]]])
    assert len(pos[0].triangles) and len(neg[0].triangles)
    assert np.asarray(pos[0].vertices)[:,0].min() >= .5-1e-6
    assert np.asarray(neg[0].vertices)[:,0].max() <= .5+1e-6
    n = tree.nodes.new('SvO3MeshFillHolesNode')
    open_box = o3d.geometry.TriangleMesh(box)
    open_box.remove_triangles_by_index([0,1])
    filled = n.process_data([[open_box], [2.]])[0]
    assert filled.is_watertight()
    assert not open_box.is_watertight()
    n = tree.nodes.new('SvO3MeshBooleanNode')
    b = o3d.geometry.TriangleMesh.create_box().translate((.4,.3,.2))
    overlap = .6*.7*.8
    for mode, volume in [('UNION',2-overlap), ('INTERSECTION',overlap), ('DIFFERENCE',1-overlap)]:
        n.operation = mode
        result = n.process_data([[box],[b],[1e-6]])[0]
        assert len(result.triangles)
        # Volume from oriented triangles, independent of duplicated seam indices.
        tri = np.asarray(result.vertices)[np.asarray(result.triangles)]
        signed = np.einsum('ij,ij->i', tri[:,0], np.cross(tri[:,1],tri[:,2])).sum()/6
        np.testing.assert_allclose(abs(signed), volume, atol=1e-5)
    np.testing.assert_array_equal(np.asarray(box.vertices), v)
    np.testing.assert_array_equal(np.asarray(box.triangles), f)
finally:
    bpy.data.node_groups.remove(tree)
