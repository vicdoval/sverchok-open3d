"""Numerical checks on the two advanced reference examples."""
from pathlib import Path
import bpy
import numpy as np
from sverchok.utils.sv_json_import import JSONImporter
from sverchok.core.update_system import prepare_input_data
root=Path(__file__).resolve().parents[1]/'json_examples'/'Sverchok-Open3d'/'Advanced workflows'
for name in ('mesh_raycasting_and_distance','solid_voxel_surface'):
    tree=bpy.data.node_groups.new('Reference '+name,'SverchCustomTreeType')
    tree.sv_process=False
    try:
        importer=JSONImporter.init_from_path(str(root/(name+'.json')))
        importer.import_into_tree(tree)
        assert not importer.has_fails
        pending={n for n in tree.nodes if n.bl_idname!='NodeFrame'}
        done=set()
        while pending:
            ready=[n for n in pending if all(l.from_node in done for s in n.inputs for l in s.links)]
            assert ready
            for node in ready:
                links=[l for s in node.inputs for l in s.links]
                if links:
                    prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])
                if node.bl_idname not in ('SvStethoscopeNodeMK2','SvViewerDrawMk5'):
                    node.process()
                done.add(node)
                pending.remove(node)
        find=lambda id:next(n for n in tree.nodes if n.bl_idname==id)
        mesh=find('SvO3TriangleMeshInNode').outputs[0].sv_get(deepcopy=False)[0]
        assert mesh.is_watertight() and len(mesh.triangles)==12
        if name=='mesh_raycasting_and_distance':
            ray=find('SvO3MeshRaycastNode')
            distances=np.asarray(ray.outputs[2].sv_get(deepcopy=False)[0])
            assert distances.shape==(81,)
            np.testing.assert_allclose(distances,2.,atol=1e-6)
            positions=np.asarray(ray.outputs[1].sv_get(deepcopy=False)[0])
            np.testing.assert_allclose(positions[:,2],-1.,atol=1e-6)
            np.testing.assert_allclose(find('SvO3MeshSpatialQueryNode').outputs[0].sv_get(deepcopy=False)[0],2.,atol=1e-6)
        else:
            grid=find('SvO3SolidVoxelizeNode').outputs[0].sv_get(deepcopy=False)[0]
            assert len(grid.get_voxels())==512
            surfaces=[n for n in tree.nodes if n.bl_idname=='SvO3VoxelGridSurfaceNode']
            assert sorted(len(n.outputs[1].sv_get(deepcopy=False)[0]) for n in surfaces)==[6,384]
    finally:
        bpy.data.node_groups.remove(tree)
