"""Validate bundled real-data import and provenance once asset is generated."""
import bpy
import json
import hashlib
import numpy as np
from pathlib import Path
from sverchok.core.update_system import prepare_input_data

root=Path(__file__).resolve().parents[1]
asset=root/'example_data'/'pittsburgh_bridge.ply'
# The preparation workflow creates the data before running the entire smoke suite.
# Normal builds without the data must not ship any graph that depends on it.
if not asset.exists():
    assert not any('PITTSBURGH_BRIDGE' in p.read_text() for p in (root/'json_examples').rglob('*.json'))
else:
    meta=json.loads(asset.with_suffix('.json').read_text())
    assert meta['license']=='CC0-1.0'
    assert hashlib.sha256(asset.read_bytes()).hexdigest()==meta['output_sha256']
    assert asset.stat().st_size < 1_600_000
    tree=bpy.data.node_groups.new('Bridge import CI','SverchCustomTreeType')
    tree.sv_process=False
    try:
        n=tree.nodes.new('SvO3ImportNode')
        n.source='PITTSBURGH_BRIDGE'
        out=tree.nodes.new('SvO3PointCloudDrawViewerNode')
        tree.links.new(n.outputs[0],out.inputs[0])
        assert n.inputs[0].hide_safe and n.outputs[1].hide_safe
        n.process()
        cloud=n.outputs[0].sv_get(deepcopy=False)[0]
        assert 50_000<=len(cloud.points)==meta['point_count']<=100_000
        assert cloud.has_colors() and not cloud.has_normals()
        assert np.isfinite(np.asarray(cloud.points)).all()
        assert 9.5<=np.ptp(np.asarray(cloud.points),axis=0).max()<=10.01
        n.source='FILE'
        assert not n.inputs[0].hide_safe
    finally:
        bpy.data.node_groups.remove(tree)
