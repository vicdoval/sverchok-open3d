import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Scene reuse CI', 'SverchCustomTreeType')
try:
    mesh = o3d.geometry.TriangleMesh.create_box()
    builder = tree.nodes.new('SvO3MeshRaycastingSceneNode')
    scene, repeated = builder.process_data([[mesh, mesh]])
    assert scene is repeated
    assert builder.outputs[0].bl_idname == 'SvO3RaycastingSceneSocket'
    q = tree.nodes.new('SvO3MeshSpatialQueryNode')
    r = tree.nodes.new('SvO3MeshRaycastNode')
    q.geometry_mode = r.geometry_mode = 'SCENE'
    for node in (q, r):
        assert node.inputs[0].bl_idname == 'SvO3RaycastingSceneSocket'
        assert node.inputs[0].is_mandatory
        tree.links.new(builder.outputs[0], node.inputs[0])
    builder.outputs[0].sv_set([scene])
    assert q.inputs[0].sv_get(deepcopy=False)[0] is scene
    assert r.inputs[0].sv_get(deepcopy=False)[0] is scene
    np.testing.assert_allclose(q.process_data([[scene], [[[2,.5,.5]]]])[0][0], [1])
    hit, pos, *_ = r.process_data([[scene], [[[-1,.5,.5]]], [[[1,0,0]]]])
    assert hit == [[True]]
    np.testing.assert_allclose(pos[0][0], [0,.5,.5], atol=1e-6)
    mesh.translate((10,0,0))
    updated = builder.process_data([[mesh]])[0]
    assert updated is not scene
    np.testing.assert_allclose(q.process_data([[scene, updated], [[[2,.5,.5]], [[2,.5,.5]]]])[0], [[1],[8]])
finally:
    bpy.data.node_groups.remove(tree)
