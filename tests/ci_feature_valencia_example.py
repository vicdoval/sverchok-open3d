"""Check bundled Valencia data integrity, attribution and actual node import."""
import bpy
import json
import hashlib
import numpy as np
from pathlib import Path

root=Path(__file__).resolve().parents[1]
asset=root/'example_data'/'Valencia.ply'
meta=json.loads(asset.with_suffix('.json').read_text())
assert meta['license']=='CC-BY-4.0'
assert 'scne.es' in meta['attribution']
assert hashlib.sha256(asset.read_bytes()).hexdigest()==meta['output_sha256']
assert asset.stat().st_size<3_300_000
tree=bpy.data.node_groups.new('Valencia import CI','SverchCustomTreeType')
tree.sv_process=False
try:
    n=tree.nodes.new('SvO3ImportNode')
    n.source='VALENCIA'
    out=tree.nodes.new('SvO3PointCloudDrawViewerNode')
    tree.links.new(n.outputs[0],out.inputs[0])
    assert n.inputs[0].hide_safe and n.outputs[1].hide_safe
    n.process()
    cloud=n.outputs[0].sv_get(deepcopy=False)[0]
    assert len(cloud.points)==meta['point_count']==116467
    assert cloud.has_colors() and not cloud.has_normals()
    pts=np.asarray(cloud.points)
    assert np.isfinite(pts).all()
    np.testing.assert_allclose([pts.min(0),pts.max(0)],meta['bounds_local'],atol=1e-6)
    n.source='FILE'
    assert not n.inputs[0].hide_safe
finally:
    bpy.data.node_groups.remove(tree)
