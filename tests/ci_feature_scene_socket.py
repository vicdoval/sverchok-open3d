import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data
from sverchok.utils.sv_itertools import process_matched

tree = bpy.data.node_groups.new('Scene reuse CI', 'SverchCustomTreeType')
try:
    mesh = o3d.geometry.TriangleMesh.create_box()
    other = o3d.geometry.TriangleMesh.create_box().translate((3,0,0))
    builder = tree.nodes.new('SvO3MeshRaycastingSceneNode')
    scene, repeated = builder.process_data([[mesh, mesh]])
    assert scene is repeated
    assert builder.outputs[0].bl_idname == 'SvO3RaycastingSceneSocket'
    q = tree.nodes.new('SvO3MeshSpatialQueryNode')
    r = tree.nodes.new('SvO3MeshRaycastNode')
    q.geometry_mode = r.geometry_mode = 'SCENE'
    for node in (q, r):
        assert node.inputs[0].bl_idname == 'SvO3RaycastingSceneSocket'
        assert node.inputs[0].name == 'O3D Scene'
        assert node.inputs[0].is_mandatory
        tree.links.new(builder.outputs[0], node.inputs[0])
    builder.outputs[0].sv_set([scene])
    for node in (q, r):
        # The current Sverchok engine propagates output caches into inputs.
        prepare_input_data([builder.outputs[0]], [node.inputs[0]])
        assert node.inputs[0].sv_get(deepcopy=False)[0] is scene
    np.testing.assert_allclose(q.process_data([[scene], [[[2,.5,.5]]]])[0][0], [1])
    hit, pos, *_ = r.process_data([[scene], [[[-1,.5,.5]]], [[[1,0,0]]]])
    assert hit == [[True]]
    np.testing.assert_allclose(pos[0][0], [0,.5,.5], atol=1e-6)

    builder.mode = 'COMBINED'
    combined, = builder.process_data([[mesh, other]])
    assert combined is not scene
    grouped = process_matched([[[mesh, other], [other]]], builder.process_data, 'REPEAT', [1], 1)
    assert len(grouped) == 2 and all(len(group) == 1 for group in grouped)
    q.mode = 'CLOSEST'
    closest = q.process_data([[combined], [[[-1,.4,.6],[5,.4,.6]]]])
    assert closest[5] == [[0,1]]
    np.testing.assert_allclose(closest[1][0], [[0,.4,.6],[4,.4,.6]], atol=1e-6)
    assert all(0 <= i < 12 for i in closest[2][0])
    q.mode = 'DISTANCE'
    np.testing.assert_allclose(q.process_data([[combined], [[[2.75,.5,.5]]]])[0][0], [.25])
    q.mode = 'OCCUPANCY'
    np.testing.assert_allclose(q.process_data([[combined], [[[.5,.5,.5],[3.5,.5,.5],[2,.5,.5]]]])[0][0], [1,1,0])
    origins = [[-1,.4,.6],[5,.4,.6],[0,2,2]]
    directions = [[1,0,0],[-1,0,0],[1,0,0]]
    hit, pos, dist, faces, normals, uv, ids = r.process_data([[combined], [origins], [directions]])
    assert hit == [[True,True,False]] and ids == [[0,1,-1]]
    assert faces[0][2] == -1 and all(0 <= i < 12 for i in faces[0][:2])
    np.testing.assert_allclose(pos[0][:2], [[0,.4,.6],[4,.4,.6]], atol=1e-6)
    r.output_numpy = True
    assert r.process_data([[combined], [origins], [directions]])[-1][0].dtype.kind == 'i'
    q.mode = 'SIGNED'
    np.testing.assert_allclose(q.process_data([[combined], [[[.5,.5,.5],[3.5,.5,.5],[2,.5,.5]]]])[0][0], [-.5,-.5,1])
    q.mode = 'DISTANCE'
    mesh.translate((10,0,0))
    builder.mode = 'INDIVIDUAL'
    updated = builder.process_data([[mesh]])[0]
    assert updated is not scene
    np.testing.assert_allclose(q.process_data([[scene, updated], [[[2,.5,.5]], [[2,.5,.5]]]])[0], [[1],[8]])
    assert builder.process_data([[]]) == []
    builder.mode = 'COMBINED'
    try:
        builder.process_data([[mesh, o3d.geometry.TriangleMesh()]])
    except ValueError:
        pass
    else:
        raise AssertionError('Empty mesh must not silently shift indices')
finally:
    bpy.data.node_groups.remove(tree)
