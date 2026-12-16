import bpy
import numpy as np
import open3d as o3d
from mathutils import Matrix
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Point cloud round trip CI','SverchCustomTreeType')
try:
    viewer = tree.nodes.new('SvO3PointCloudObjectViewerNode')
    reader = tree.nodes.new('SvO3PointCloudObjectInNode')
    pts = np.array([[0,1,2],[3,4,5],[6,7,8]],dtype=float)
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    c.colors = o3d.utility.Vector3dVector(np.tile([.2,.4,.6],(3,1)))
    c.normals = o3d.utility.Vector3dVector(np.tile([1.,1.,0.],(3,1)))
    viewer.radius = .25
    obj, = viewer.sync_clouds([c],bpy.context)
    obj.matrix_world = Matrix.Translation((10,20,30)) @ Matrix.Diagonal((2.,3.,4.,1.))
    bpy.context.view_layer.update()
    clouds,radii,matrices = reader.process_objects([obj])
    np.testing.assert_array_equal(np.asarray(clouds[0].points),pts)
    np.testing.assert_allclose(np.asarray(clouds[0].colors),np.asarray(c.colors),atol=1e-6)
    np.testing.assert_array_equal(np.asarray(clouds[0].normals),np.asarray(c.normals))
    np.testing.assert_allclose(radii[0],.25)
    np.testing.assert_allclose(np.asarray(matrices[0]),np.asarray(obj.matrix_world))
    reader.coordinates = 'WORLD'
    reader.output_numpy = True
    clouds,radii,matrices = reader.process_objects([obj],bpy.context.evaluated_depsgraph_get())
    np.testing.assert_allclose(np.asarray(clouds[0].points),pts*[2,3,4]+[10,20,30])
    expected = np.array([.5,1/3,0])
    expected /= np.linalg.norm(expected)
    np.testing.assert_allclose(np.asarray(clouds[0].normals),np.tile(expected,(3,1)),atol=1e-6)
    np.testing.assert_allclose(radii[0],.25)
    reader.coordinates = 'LOCAL'
    reader.color_name = ''
    reader.normal_name = ''
    out = reader.process_objects([obj])[0][0]
    assert not out.has_colors() and not out.has_normals()
    tree.links.new(viewer.outputs[0],reader.inputs[0])
    sink = tree.nodes.new('SvO3PointCloudOutNode')
    tree.links.new(reader.outputs[0],sink.inputs[0])
    viewer.outputs[0].sv_set([obj])
    prepare_input_data([viewer.outputs[0]],[reader.inputs[0]])
    reader.process()
    np.testing.assert_array_equal(np.asarray(reader.outputs[0].sv_get()[0].points),pts)
    np.testing.assert_array_equal(np.asarray(c.points),pts)
    obj, = viewer.sync_clouds([o3d.geometry.PointCloud()],bpy.context)
    assert not len(reader.process_objects([obj])[0][0].points)
finally:
    bpy.data.node_groups.remove(tree)
