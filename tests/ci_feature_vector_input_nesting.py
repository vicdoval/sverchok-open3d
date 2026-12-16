"""Verify single-vector inputs do not introduce a spurious object level."""
import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Vector input nesting CI','SverchCustomTreeType')
try:
    mesh = o3d.geometry.TriangleMesh.create_box()
    mesh_source = tree.nodes.new('SvO3TriangleMeshInNode')
    mesh_source.outputs[0].sv_set([mesh,mesh])
    for name in ('SvO3SolidVoxelizeNode','SvO3MeshSliceNode','SvO3MeshClipPlaneNode'):
        node = tree.nodes.new(name)
        tree.links.new(mesh_source.outputs[0],node.inputs[0])
        if name == 'SvO3SolidVoxelizeNode':
            node.voxel_size = .25
            sink = tree.nodes.new('SvO3VoxelGridOutNode')
        elif name == 'SvO3MeshSliceNode':
            sink = tree.nodes.new('SvViewerDrawMk5')
        else:
            sink = tree.nodes.new('SvO3TriangleMeshOutNode')
        tree.links.new(node.outputs[0],sink.inputs[0])
        prepare_input_data([mesh_source.outputs[0]],[node.inputs[0]])
        node.process()
        out = node.outputs[0].sv_get(deepcopy=False)
        assert len(out)==2, (name,len(out))
        if name == 'SvO3SolidVoxelizeNode':
            assert all(len(g.get_voxels())==64 for g in out)
        elif name == 'SvO3MeshClipPlaneNode':
            assert all(isinstance(m,o3d.geometry.TriangleMesh) for m in out)
        else:
            assert all(len(sections)==1 for sections in out)
    # Standard Sverchok vector socket structure: one list containing two vectors.
    solid = tree.nodes.new('SvO3SolidVoxelizeNode')
    solid.voxel_size = .25
    vector = tree.nodes.new('GenVectorsNode')
    sink = tree.nodes.new('SvO3VoxelGridOutNode')
    tree.links.new(mesh_source.outputs[0],solid.inputs[0])
    tree.links.new(vector.outputs[0],solid.inputs['Origin'])
    tree.links.new(solid.outputs[0],sink.inputs[0])
    vector.outputs[0].sv_set([[[0,0,0],[.125,0,0]]])
    prepare_input_data([mesh_source.outputs[0],vector.outputs[0]],[solid.inputs[0],solid.inputs['Origin']])
    solid.process()
    out = solid.outputs[0].sv_get(deepcopy=False)
    assert len(out)==2
    np.testing.assert_allclose(out[1].origin,[.125,0,0])
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0]]))
    cloud.normals = o3d.utility.Vector3dVector([[0,0,-1]]*3)
    source = tree.nodes.new('SvO3PointCloudInNode')
    source.outputs[0].sv_set([cloud,cloud])
    orient = tree.nodes.new('SvO3PointCloudOrientNormalsNode')
    sink = tree.nodes.new('SvO3PointCloudOutNode')
    tree.links.new(source.outputs[0],orient.inputs[0])
    tree.links.new(orient.outputs[0],sink.inputs[0])
    prepare_input_data([source.outputs[0]],[orient.inputs[0]])
    orient.process()
    out = orient.outputs[0].sv_get(deepcopy=False)
    assert len(out)==2
    for c in out:
        np.testing.assert_allclose(np.asarray(c.normals),[[0,0,1]]*3)
finally:
    bpy.data.node_groups.remove(tree)
