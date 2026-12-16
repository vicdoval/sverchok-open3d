import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.voxel_grid import voxel_map, grid_boolean, grid_surface

tree = bpy.data.node_groups.new('Solid voxel CI','SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    v = np.asarray(box.vertices).copy()
    node = tree.nodes.new('SvO3SolidVoxelizeNode')
    node.batch_size = 7
    a = node.process_data([[box],[.25],[[0,0,0]]])[0]
    assert set(voxel_map(a)) == {(x,y,z) for x in range(4) for y in range(4) for z in range(4)}
    other = o3d.geometry.TriangleMesh.create_box().translate((.5,0,0))
    b = node.process_data([[other],[.25],[[0,0,0]]])[0]
    assert len(voxel_map(grid_boolean(a,b,'INTERSECTION'))) == 32
    assert len(voxel_map(grid_boolean(a,b,'UNION'))) == 96
    vs,fs = grid_surface(a)
    assert len(fs) == 96
    np.testing.assert_array_equal(np.asarray(box.vertices),v)
    shifted = node.process_data([[box],[.25],[[1,1,1]]])[0]
    assert set(voxel_map(shifted)) == {(x,y,z) for x in range(-4,0) for y in range(-4,0) for z in range(-4,0)}
    node.max_cells = 10
    try:
        node.process_data([[box],[.25],[[0,0,0]]])
    except ValueError as exc:
        assert 'limit' in str(exc)
    else:
        raise AssertionError('Cell limit not enforced')
    box.remove_triangles_by_index([0,1])
    try:
        node.process_data([[box],[.25],[[0,0,0]]])
    except ValueError as exc:
        assert 'watertight' in str(exc)
    else:
        raise AssertionError('Open mesh accepted')
finally:
    bpy.data.node_groups.remove(tree)
