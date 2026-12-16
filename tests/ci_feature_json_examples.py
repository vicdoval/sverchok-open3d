"""Import the example library and evaluate newly authored workflows."""
import json
from pathlib import Path
import bpy
import numpy as np
from sverchok.utils.sv_json_import import JSONImporter
from sverchok.core.update_system import prepare_input_data

root=Path(__file__).resolve().parents[1]/'json_examples'/'Sverchok-Open3d'
legacy={'deform_as_rigid_as_possible_arc','random_surface','smooth_remesh'}
skip={'SvStethoscopeNodeMK2','SvViewerDrawMk5','SvViewerDrawMk4',
      'SvO3PointCloudDrawViewerNode','SvO3TriangleMeshDrawViewerNode'}
assert {p.name for p in root.iterdir() if p.is_dir()}=={'TriangleMesh','Point Cloud','Advanced workflows'}
for category in sorted(root.iterdir()):
    if not category.is_dir():
        continue
    paths=sorted(category.glob('*.json'))
    assert len(paths)==10,category
    for path in paths:
        print('Example:',category.name,path.stem)
        spec=json.loads(path.read_text())
        data=spec.get('main_tree',spec)
        tree=bpy.data.node_groups.new('Example '+path.stem,'SverchCustomTreeType')
        tree.sv_process=False
        objects_before={o.name for o in bpy.data.objects}
        try:
            importer=JSONImporter.init_from_path(str(path))
            importer.import_into_tree(tree)
            assert not importer.has_fails, (path,importer.fail_massage)
            assert len(tree.nodes)==len(data['nodes']),path
            assert len(tree.links)==len(data.get('update_lists',data.get('links',[]))),path
            nodes=[n for n in tree.nodes if n.bl_idname!='NodeFrame']
            frames=[n for n in tree.nodes if n.bl_idname=='NodeFrame']
            assert len(frames)>=2 and all(n.label for n in frames),path
            assert all(n.parent is not None for n in nodes),path
            if path.stem in legacy:
                continue
            assert all(not n.label for n in nodes),path
            pending=set(nodes)
            done=set()
            while pending:
                ready=[n for n in pending if all(l.from_node in done for s in n.inputs for l in s.links)]
                assert ready, (path,'dependency cycle')
                for node in ready:
                    links=[l for s in node.inputs for l in s.links]
                    if links:
                        prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])
                    if node.bl_idname not in skip:
                        try:
                            node.process()
                        except Exception as exc:
                            raise RuntimeError(f'{path.stem}: {node.name}') from exc
                    pending.remove(node)
                    done.add(node)
            if path.stem in ('point_cloud_density_and_radius','point_cloud_local_analysis'):
                cloud=next(n for n in nodes if n.bl_idname=='SvO3PointCloudInNode').outputs[0].sv_get(deepcopy=False)[0]
                assert len(cloud.points)==432
                density=np.asarray(next(n for n in nodes if n.bl_idname=='SvO3PointCloudDensityNode').outputs[0].sv_get(deepcopy=False)[0])
                assert density.shape==(432,) and np.isfinite(density).all() and (density>0).all()
        finally:
            bpy.data.node_groups.remove(tree)
            # Native viewers deliberately retain objects on node deletion.
            for obj in list(bpy.data.objects):
                if obj.name not in objects_before:
                    d=obj.data
                    bpy.data.objects.remove(obj,do_unlink=True)
                    if d and not d.users and isinstance(d,bpy.types.PointCloud):
                        bpy.data.pointclouds.remove(d)
print('Example library: 30 JSON imports, 27 evaluated workflows')
