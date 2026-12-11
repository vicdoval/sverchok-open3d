"""Import the shipped examples and evaluate their computational nodes."""
import json
from pathlib import Path
import bpy
import numpy as np
from sverchok.utils.sv_json_import import JSONImporter
from sverchok.core.update_system import prepare_input_data

root = Path(__file__).resolve().parents[1] / 'json_examples' / 'Open3d'
for name in ('point_cloud_density_and_radius','point_cloud_local_analysis'):
    path = root / (name+'.json')
    spec = json.loads(path.read_text())
    tree = bpy.data.node_groups.new('Example '+name,'SverchCustomTreeType')
    try:
        importer = JSONImporter.init_from_path(str(path))
        importer.import_into_tree(tree)
        assert not importer.has_fails, importer.fail_massage
        assert len(tree.nodes)==len(spec['nodes'])
        assert len(tree.links)==len(spec['update_lists'])
        # Explicit topological processing with actual Sverchok socket propagation.
        pending = set(tree.nodes)
        done = set()
        while pending:
            ready = [n for n in pending if all(l.from_node in done for s in n.inputs for l in s.links)]
            assert ready, 'Example dependency cycle'
            for node in ready:
                links = [l for s in node.inputs for l in s.links]
                if links:
                    prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])
                if node.bl_idname not in ('SvStethoscopeNodeMK2','SvO3PointCloudDrawViewerNode'):
                    node.process()
                done.add(node)
                pending.remove(node)
        cloud = tree.nodes['Point Cloud'].outputs[0].sv_get(deepcopy=False)[0]
        assert len(cloud.points)==432
        density = np.asarray(tree.nodes['Density'].outputs[0].sv_get(deepcopy=False)[0])
        assert density.shape==(432,) and np.isfinite(density).all() and (density>0).all()
        if 'Native Viewer' in tree.nodes:
            objects = tree.nodes['Native Viewer'].owned_objects()
            assert len(objects)==1 and len(objects[0].data.points)==432
        if 'Local Features' in tree.nodes:
            planarity = np.asarray(tree.nodes['Local Features'].outputs[4].sv_get(deepcopy=False)[0])
            assert planarity.shape==(432,) and (planarity>=0).all() and (planarity<=1).all()
    finally:
        bpy.data.node_groups.remove(tree)
