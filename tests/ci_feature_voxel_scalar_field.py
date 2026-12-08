import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Voxel field CI','SverchCustomTreeType')
try:
    grid = o3d.geometry.VoxelGrid()
    grid.origin = np.array([1.,2.,3.])
    grid.voxel_size = 2.
    grid.add_voxel(o3d.geometry.Voxel(np.array([0,0,0],dtype=np.int32),np.ones(3)))
    node = tree.nodes.new('SvO3VoxelGridScalarFieldNode')
    node.batch_size = 2
    node.interpolation = 'CELL'
    f,repeat = node.process_data([[grid,grid]])
    assert f is repeat
    np.testing.assert_array_equal(f.evaluate_grid([.9,1,2,2.99,3,1e20],3,4),[0,1,1,1,0,0])
    node.interpolation = 'LINEAR'
    g = node.process_data([[grid]])[0]
    np.testing.assert_allclose(g.evaluate_grid([0,1,2,3,4],3,4),[0,.5,1,.5,0])
    np.testing.assert_allclose(g.evaluate(1,2,3),.125)
    assert g.evaluate_grid([],[],[]).shape == (0,)
    assert g.evaluate_grid(np.ones((2,2)),3,4).shape == (2,2)
    grid.add_voxel(o3d.geometry.Voxel(np.array([1,0,0],dtype=np.int32),np.ones(3)))
    assert g.evaluate(4,3,4) == 0
    assert node.process_data([[grid]])[0].evaluate(4,3,4) == 1
    empty = o3d.geometry.VoxelGrid()
    empty.voxel_size = 1.
    assert node.process_data([[empty]])[0].evaluate(0,0,0) == 0
finally:
    bpy.data.node_groups.remove(tree)
