import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Voxel grid CI','SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box()
    v = np.asarray(box.vertices).copy()
    builder = tree.nodes.new('SvO3VoxelizeNode')
    reader = tree.nodes.new('SvO3VoxelGridOutNode')
    query = tree.nodes.new('SvO3VoxelGridQueryNode')
    grid = builder.process_data([[box],[.1]])[0]
    for node in (reader,query):
        tree.links.new(builder.outputs[0],node.inputs[0])
    builder.outputs[0].sv_set([grid])
    for node in (reader,query):
        prepare_input_data([builder.outputs[0]],[node.inputs[0]])
        assert node.inputs[0].sv_get(deepcopy=False)[0] is grid
    assert query.process_data([[grid],[[[0,.5,.5],[.5,.5,.5],[10,10,10]]]]) == [[True,False,False]]
    reader.output_numpy = True
    centers,ids,colors,origin,size = reader.process_data([[grid]])
    assert size == [.1] and centers[0].shape == ids[0].shape
    np.testing.assert_allclose(centers[0],np.array([grid.get_voxel_center_coordinate(i.astype(np.int32)) for i in ids[0]]))
    assert all(query.process_data([[grid],[centers[0]]])[0])
    np.testing.assert_array_equal(np.asarray(box.vertices),v)
    assert builder.inputs[0].bl_idname == 'SvStringsSocket'
    assert builder.inputs[0].name == 'O3D Geometry'
    assert builder.outputs[0].name == 'O3D Grid'
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0],[.01,0,0],[1,0,0]]))
    cloud.colors = o3d.utility.Vector3dVector([[1,0,0],[0,1,0],[0,0,1]])
    grid = builder.process_data([[cloud],[.2]])[0]
    centers,ids,colors,*_ = reader.process_data([[grid]])
    assert len(centers[0]) == 2
    np.testing.assert_allclose(colors[0],[[.5,.5,0,1],[0,0,1,1]])
    # Geometry dispatch is automatic, even with mixed input types.
    mixed = builder.process_data([[box,cloud],[.2,.2]])
    assert len(mixed)==2 and len(mixed[0].get_voxels())>len(mixed[1].get_voxels())
    source=tree.nodes.new('SvO3PointCloudInNode')
    tree.links.new(source.outputs[0],builder.inputs[0])
    source.outputs[0].sv_set([cloud])
    prepare_input_data([source.outputs[0]],[builder.inputs[0]])
    builder.process()
    assert len(builder.outputs[0].sv_get(deepcopy=False)[0].get_voxels())==2
    empty = builder.process_data([[o3d.geometry.PointCloud()],[.2]])[0]
    assert reader.process_data([[empty]])[0][0].shape == (0,3)
finally:
    bpy.data.node_groups.remove(tree)
