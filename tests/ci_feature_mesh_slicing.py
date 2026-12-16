import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Mesh sections CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    original = np.asarray(box.vertices).copy()
    node = tree.nodes.new('SvO3MeshSliceNode')
    offsets = [.75, .25, 2., .75]
    node.output_numpy = True
    vs, es = node.process_data([[box], [[0,0,0]], [[0,0,2]], [offsets]])
    assert len(vs[0]) == len(es[0]) == 4
    for i in [0,1,3]:
        v,e = vs[0][i],es[0][i]
        assert len(v) and len(e)
        np.testing.assert_allclose(v[:,2], offsets[i], atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1).sum(),4,atol=1e-6)
        assert e.min() >= 0 and e.max() < len(v)
    assert vs[0][2].shape == (0,3) and es[0][2].shape == (0,2)
    np.testing.assert_array_equal(np.asarray(box.vertices),original)
    vs,es = node.process_data([[o3d.geometry.TriangleMesh()],[[0,0,0]],[[0,0,1]],[[0]]])
    assert not len(vs[0][0]) and not len(es[0][0])
finally:
    bpy.data.node_groups.remove(tree)
