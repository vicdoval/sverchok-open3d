import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene

tree = bpy.data.node_groups.new('Thickness CI','SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box(width=2)
    other = o3d.geometry.TriangleMesh.create_box(width=.5).translate((1,0,0))
    scene = make_combined_scene([box,other])
    node = tree.nodes.new('SvO3MeshThicknessNode')
    node.geometry_mode = 'SCENE'
    node.output_numpy = True
    origins = [[-1,.4,.6],[3,.4,.6],[0,2,2]]
    directions = [[2,0,0],[-3,0,0],[1,0,0]]
    valid,t,entry,exit,ids,ef,xf = node.process_data([[scene],[origins],[directions]])
    np.testing.assert_array_equal(valid[0],[True,True,False])
    np.testing.assert_allclose(t[0][:2],[2,2],atol=1e-6)
    np.testing.assert_allclose(entry[0][:2],[[0,.4,.6],[2,.4,.6]],atol=1e-6)
    np.testing.assert_allclose(exit[0][:2],[[2,.4,.6],[0,.4,.6]],atol=1e-6)
    np.testing.assert_array_equal(ids[0],[0,0,-1])
    assert np.isnan(t[0][2]) and ef[0][2] == xf[0][2] == -1
    separate = o3d.geometry.TriangleMesh.create_box(width=.5).translate((4,0,0))
    scene = make_combined_scene([box,separate])
    valid,t,entry,exit,ids,*_ = node.process_data([[scene],[[[5,.4,.6]]],[[[-1,0,0]]]])
    assert valid[0][0] and ids[0][0] == 1
    np.testing.assert_allclose(t[0],[.5],atol=1e-6)
finally:
    bpy.data.node_groups.remove(tree)
