import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene

tree = bpy.data.node_groups.new('Visibility CI','SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    other = o3d.geometry.TriangleMesh.create_box().translate((3,0,0))
    scene = make_combined_scene([box,other])
    node = tree.nodes.new('SvO3MeshVisibilityNode')
    node.geometry_mode = 'SCENE'
    node.output_numpy = True
    origins = [[-1,.4,.6],[-1,.4,.6],[-1,.4,.6],[2,.4,.6],[2,2,2],[0,.4,.6],[2,.4,.6]]
    targets = [[2,.4,.6],[-.5,.4,.6],[0,.4,.6],[5,.4,.6],[2,2,2],[-1,.4,.6],[1.5,.4,.6]]
    visible,pos,dist,meshes,faces = node.process_data([[scene],[origins],[targets]])
    np.testing.assert_array_equal(visible[0],[False,True,True,False,True,True,True])
    np.testing.assert_array_equal(meshes[0],[0,-1,-1,1,-1,-1,-1])
    np.testing.assert_allclose(dist[0][[0,3]],[1,1],atol=1e-6)
    np.testing.assert_allclose(pos[0][[0,3]],[[0,.4,.6],[3,.4,.6]],atol=1e-6)
    assert np.isnan(pos[0][1]).all() and np.isinf(dist[0][1])
    assert faces[0][1] == -1
    result = node.process_data([[scene],[[[-1,.4,.6]]],[[[-.5,.4,.6],[2,.4,.6]]]])
    np.testing.assert_array_equal(result[0][0],[True,False])
finally:
    bpy.data.node_groups.remove(tree)
