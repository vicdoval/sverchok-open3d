import json
from pathlib import Path
import bpy
import numpy as np
from sverchok.utils.sv_json_import import JSONImporter
from sverchok.core.update_system import prepare_input_data

root = Path(__file__).resolve().parents[1] / 'json_examples' / 'Open3d'
for name in ('mesh_raycasting_and_distance','solid_voxel_surface'):
    path = root / (name+'.json')
    spec = json.loads(path.read_text())
    tree = bpy.data.node_groups.new('Example '+name,'SverchCustomTreeType')
    try:
        importer = JSONImporter.init_from_path(str(path))
        importer.import_into_tree(tree)
        assert not importer.has_fails, importer.fail_massage
        assert len(tree.nodes)==len(spec['nodes'])
        assert len(tree.links)==len(spec['update_lists'])
        pending = set(tree.nodes)
        done = set()
        while pending:
            ready = [n for n in pending if all(l.from_node in done for s in n.inputs for l in s.links)]
            assert ready
            for node in ready:
                links = [l for s in node.inputs for l in s.links]
                if links:
                    prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])
                if node.bl_idname not in ('SvStethoscopeNodeMK2','SvViewerDrawMk5'):
                    node.process()
                done.add(node)
                pending.remove(node)
        mesh = tree.nodes['Mesh'].outputs[0].sv_get(deepcopy=False)[0]
        assert mesh.is_watertight() and len(mesh.triangles)==12
        if name == 'mesh_raycasting_and_distance':
            ray = tree.nodes['Raycast']
            distances = np.asarray(ray.outputs[2].sv_get(deepcopy=False)[0])
            assert distances.shape==(81,)
            np.testing.assert_allclose(distances,2.,atol=1e-6)
            positions = np.asarray(ray.outputs[1].sv_get(deepcopy=False)[0])
            np.testing.assert_allclose(positions[:,2],-1.,atol=1e-6)
            np.testing.assert_allclose(tree.nodes['Distance'].outputs[0].sv_get(deepcopy=False)[0],2.,atol=1e-6)
        else:
            grid = tree.nodes['Solid Voxelize'].outputs[0].sv_get(deepcopy=False)[0]
            assert len(grid.get_voxels())==512
            assert len(tree.nodes['Surface'].outputs[1].sv_get(deepcopy=False)[0])==384
            assert len(tree.nodes['Greedy'].outputs[1].sv_get(deepcopy=False)[0])==6
    finally:
        bpy.data.node_groups.remove(tree)
