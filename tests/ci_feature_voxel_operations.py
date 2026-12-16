import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.voxel_grid import voxel_map

def make(origin, cells):
    g = o3d.geometry.VoxelGrid()
    g.origin = np.asarray(origin,dtype=float)
    g.voxel_size = 1.
    for cell in cells:
        g.add_voxel(o3d.geometry.Voxel(np.asarray(cell,dtype=np.int32),np.array([1.,0.,0.])))
    return g

tree = bpy.data.node_groups.new('Voxel ops CI','SverchCustomTreeType')
try:
    a = make([0,0,0],[(0,0,0),(1,0,0)])
    b = make([1,0,0],[(0,0,0),(1,0,0)])
    boolean = tree.nodes.new('SvO3VoxelGridBooleanNode')
    for mode,expected in [('UNION',{0,1,2}),('INTERSECTION',{1}),('DIFFERENCE',{0}),('XOR',{0,2})]:
        boolean.operation = mode
        g = boolean.process_data([[a],[b]])[0]
        assert set(voxel_map(g)) == {(x,0,0) for x in expected}
    assert len(voxel_map(a)) == len(voxel_map(b)) == 2
    try:
        boolean.process_data([[a],[make([.5,0,0],[(0,0,0)])]])
    except ValueError:
        pass
    else:
        raise AssertionError('Misaligned lattice accepted')
    surface = tree.nodes.new('SvO3VoxelGridSurfaceNode')
    surface.output_numpy = True
    vs,fs = surface.process_data([[a]])
    v,f = vs[0],fs[0]
    assert v.shape == (12,3) and f.shape == (10,4)
    t = v[np.concatenate((f[:,[0,1,2]],f[:,[0,2,3]]))]
    volume = np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6
    np.testing.assert_allclose(volume,2)
    vs,fs = surface.process_data([[make([0,0,0],[])]])
    assert vs[0].shape == (0,3) and fs[0].shape == (0,4)
finally:
    bpy.data.node_groups.remove(tree)
