import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Cloud spatial index CI','SverchCustomTreeType')
try:
    pts = np.random.default_rng(42).normal(size=(50,3))
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    builder = tree.nodes.new('SvO3PointCloudSpatialIndexNode')
    near = tree.nodes.new('SvO3PointCloudNeighborsNode')
    pca = tree.nodes.new('SvO3PointCloudLocalFeaturesNode')
    idx,again = builder.process_data([[cloud,cloud]])
    assert idx is again
    search = idx.search()
    assert search is idx.search()
    expected = near.process_data([[cloud],[pts[:5]],[4],[.5]])
    expected_pca = pca.process_data([[cloud],[9]])
    builder.outputs[0].sv_set([idx])
    for node in (near,pca):
        node.geometry_mode = 'INDEX'
        assert node.inputs[0].bl_idname == 'SvO3PointCloudIndexSocket'
        assert node.inputs[0].name == 'O3D Point Cloud Index'
        tree.links.new(builder.outputs[0],node.inputs[0])
        prepare_input_data([builder.outputs[0]],[node.inputs[0]])
        assert node.inputs[0].sv_get(deepcopy=False)[0] is idx
    assert near.process_data([[idx],[pts[:5]],[4],[.5]]) == expected
    for a,b in zip(pca.process_data([[idx],[9]]),expected_pca):
        np.testing.assert_allclose(a,b)
    near.mode = 'HYBRID'
    near.process_data([[idx],[pts[:5]],[4],[.5]])
    near.process_data([[idx],[pts[:5]],[4],[.8]])
    assert len(idx._indices)==2 and idx.search() is search
    cloud.translate((100,0,0))
    np.testing.assert_array_equal(idx.points,pts)
    assert near.process_data([[idx],[pts[:1]],[1],[.5]])[0] == [[[0]]]
    assert not idx.points.flags.writeable
    empty = builder.process_data([[o3d.geometry.PointCloud()]])[0]
    assert empty.search() is None
finally:
    bpy.data.node_groups.remove(tree)
