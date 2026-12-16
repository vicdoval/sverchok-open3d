import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_combined_scene

tree = bpy.data.node_groups.new('Spatial fields CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    other = o3d.geometry.TriangleMesh.create_box().translate((3,0,0))
    scene = make_combined_scene([box, other])
    scalar = tree.nodes.new('SvO3MeshScalarFieldNode')
    scalar.geometry_mode = 'SCENE'
    scalar.batch_size = 2
    scalar.samples = 2
    x = np.array([.5, 2., 3.5, 5.])
    for mode, expected in [('DISTANCE', [.5,1,.5,1]), ('SIGNED', [-.5,1,-.5,1]), ('OCCUPANCY',[1,0,1,0])]:
        scalar.mode = mode
        f = scalar.process_data([[scene]])[0]
        assert f.scene is scene
        np.testing.assert_allclose(f.evaluate_grid(x,.5,.5), expected, atol=1e-6)
        np.testing.assert_allclose(f.evaluate(.5,.5,.5), expected[0], atol=1e-6)
        assert f.evaluate_grid([],[],[]).shape == (0,)
        assert f.evaluate_grid(x.reshape(2,2), .5,.5).shape == (2,2)
    vector = tree.nodes.new('SvO3MeshVectorFieldNode')
    vector.geometry_mode = 'SCENE'
    vector.batch_size = 1
    for mode, expected in [('DISPLACEMENT',[-1,0,0]),('POSITION',[4,.4,.6]),('NORMAL',[1,0,0])]:
        vector.mode = mode
        f = vector.process_data([[scene]])[0]
        assert f.scene is scene
        np.testing.assert_allclose(f.evaluate(5,.4,.6), expected, atol=1e-6)
        assert all(len(a)==0 for a in f.evaluate_grid([],[],[]))
    scalar.geometry_mode = 'MESH'
    scalar.mode = 'SIGNED'
    f = scalar.process_data([[box]])[0]
    box.translate((10,0,0))
    np.testing.assert_allclose(f.evaluate(.5,.5,.5), -.5, atol=1e-6)
finally:
    bpy.data.node_groups.remove(tree)
