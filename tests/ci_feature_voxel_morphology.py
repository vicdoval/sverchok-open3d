import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.voxel_grid import voxel_map

def make(cells):
    g = o3d.geometry.VoxelGrid()
    g.origin = np.array([1.,2.,3.])
    g.voxel_size = .25
    for cell in cells:
        g.add_voxel(o3d.geometry.Voxel(np.asarray(cell,dtype=np.int32),np.array([1.,0.,0.])))
    return g

tree = bpy.data.node_groups.new('Voxel morphology CI','SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3VoxelGridMorphologyNode')
    one = make([(0,0,0)])
    for conn,n in [('6',7),('26',27)]:
        node.connectivity = conn
        node.operation = 'DILATE'
        result = node.process_data([[one],[1]])[0]
        assert len(voxel_map(result)) == n
        assert result.voxel_size == .25
        np.testing.assert_array_equal(result.origin,one.origin)
        np.testing.assert_array_equal(voxel_map(result)[(0,0,0)],[1,0,0])
        np.testing.assert_array_equal(voxel_map(result)[(1,0,0)],[.5,.5,.5])
        node.operation = 'ERODE'
        assert set(voxel_map(node.process_data([[result],[1]])[0])) == {(0,0,0)}
    node.operation = 'OPEN'
    assert not voxel_map(node.process_data([[one],[1]])[0])
    cube = {(x,y,z) for x in range(3) for y in range(3) for z in range(3)}
    hollow = make(cube-{(1,1,1)})
    node.operation = 'CLOSE'
    assert set(voxel_map(node.process_data([[hollow],[1]])[0])) == cube
    assert len(voxel_map(hollow)) == 26 and len(voxel_map(one)) == 1
    assert set(voxel_map(node.process_data([[hollow],[0]])[0])) == cube-{(1,1,1)}
    node.operation = 'DILATE'
    node.max_cells = 10
    try:
        node.process_data([[one],[1]])
    except ValueError as exc:
        assert 'Max Cells' in str(exc)
    else:
        raise AssertionError('Cell limit not enforced')
finally:
    bpy.data.node_groups.remove(tree)
