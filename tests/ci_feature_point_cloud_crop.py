"""Native point selection, attributes, orientation and linked socket nesting."""
import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Point Cloud Crop CI','SverchCustomTreeType')
try:
    pts = np.array([[-2,0,0],[-1,0,0],[0,0,0],[1,0,0],[2,0,0],
                    [0,1.5,0],[0,0,2],[1,1,0]],dtype=float)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    colors = np.arange(24,dtype=float).reshape(8,3)/24
    normals = np.tile([0.,0.,1.],(8,1))
    covariances = np.repeat(np.eye(3)[None,:,:],8,axis=0)*np.arange(1,9)[:,None,None]
    cloud.colors = o3d.utility.Vector3dVector(colors)
    cloud.normals = o3d.utility.Vector3dVector(normals)
    cloud.covariances = o3d.utility.Matrix3dVector(covariances)
    node = tree.nodes.new('SvO3PointCloudCropNode')

    def run(center=(0,0,0),size=(2,2,2),rotation=(0,0,0),source=cloud):
        clouds,ids = node.process_data([[source],[center],[size],[rotation]])
        return clouds[0],ids[0]

    # Inclusive boundary, complement, attribute order and copy independence.
    for invert,expected in [(False,[1,2,3,7]),(True,[0,4,5,6])]:
        node.invert = invert
        result,ids = run()
        assert ids==expected
        np.testing.assert_array_equal(np.asarray(result.points),pts[expected])
        np.testing.assert_array_equal(np.asarray(result.colors),colors[expected])
        np.testing.assert_array_equal(np.asarray(result.normals),normals[expected])
        np.testing.assert_array_equal(np.asarray(result.covariances),covariances[expected])
        result.translate((10,0,0))
        np.testing.assert_array_equal(np.asarray(cloud.points),pts)

    # Rotated long thin box (avoid floating point ambiguity at rotated boundaries).
    node.invert = False
    node.mode = 'OBB'
    assert not node.inputs['Rotation'].hide_safe
    result,ids = run(size=(3.2,.6,1),rotation=(0,0,90))
    assert ids==[2,5]
    node.output_numpy = True
    _,ids = run(size=(3.2,.6,1),rotation=(0,0,90))
    np.testing.assert_array_equal(ids,[2,5])
    assert ids.dtype==np.int64

    # Empty input and empty selection; reject invalid active geometry settings.
    node.mode = 'AABB'
    assert node.inputs['Rotation'].hide_safe
    node.output_numpy = False
    for result,ids in (run(source=o3d.geometry.PointCloud()),run(center=(20,20,20))):
        assert len(result.points)==0 and ids==[]
    for kwargs in (dict(size=(1,0,1)),dict(center=(np.nan,0,0)),dict(size=(1,np.inf,1))):
        try:
            run(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid crop box accepted')
    node.mode = 'OBB'
    try:
        run(rotation=(0,np.nan,0))
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid rotation accepted')

    # Real Sverchok graph: two boxes on one cloud; cloud-only native fast path.
    node.mode = 'AABB'
    source = tree.nodes.new('SvO3PointCloudInNode')
    source.outputs[0].sv_set([cloud])
    centers = tree.nodes.new('GenVectorsNode')
    centers.outputs[0].sv_set([[[-1.5,0,0],[1.5,0,0]]])
    sink = tree.nodes.new('SvO3PointCloudOutNode')
    tree.links.new(source.outputs[0],node.inputs[0])
    tree.links.new(centers.outputs[0],node.inputs['Center'])
    tree.links.new(node.outputs[0],sink.inputs[0])
    prepare_input_data([source.outputs[0],centers.outputs[0]],[node.inputs[0],node.inputs['Center']])
    node.process()
    selected = node.outputs[0].sv_get(deepcopy=False)
    assert len(selected)==2
    np.testing.assert_array_equal(np.asarray(selected[0].points),pts[[0,1]])
    np.testing.assert_array_equal(np.asarray(selected[1].points),pts[[3,4]])
    # Indices-only output, including the complement, without constructing output clouds.
    tree.links.remove(sink.inputs[0].links[0])
    watch = tree.nodes.new('SvStethoscopeNodeMK2')
    tree.links.new(node.outputs[1],watch.inputs[0])
    node.invert = True
    prepare_input_data([source.outputs[0],centers.outputs[0]],[node.inputs[0],node.inputs['Center']])
    node.process()
    assert node.outputs[1].sv_get(deepcopy=False)==[[2,3,4,5,6,7],[0,1,2,5,6,7]]
finally:
    bpy.data.node_groups.remove(tree)
