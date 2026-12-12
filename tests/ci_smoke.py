"""Headless registration and actual Open3D geometry smoke tests."""
import bpy
import numpy as np
import open3d as o3d

bpy.ops.preferences.addon_enable(module="sverchok")
bpy.ops.preferences.addon_enable(module="sverchok_open3d")
assert "sverchok_open3d" in bpy.context.preferences.addons

from sverchok_open3d.nodes_index import nodes_index

def node_ids(config):
    if isinstance(config, dict):
        for value in config.values():
            yield from node_ids(value)
    elif isinstance(config, list):
        for item in config:
            yield from node_ids(item)
    elif isinstance(config, tuple) and len(config) == 2:
        yield config[1]

tree = bpy.data.node_groups.new("Open3D CI", "SverchCustomTreeType")
try:
    ids = list(node_ids(nodes_index()))
    assert ids
    for node_id in ids:
        node = tree.nodes.new(node_id)
        assert node.bl_idname == node_id
        tree.nodes.remove(node)

    mesh = o3d.geometry.TriangleMesh.create_box()
    node = tree.nodes.new("SvO3TriangleMeshIntersectNode")
    shifted = o3d.geometry.TriangleMesh.create_box().translate((2, 0, 0))
    assert node.process_data([[mesh, mesh], [mesh, shifted]]) == [True, False]
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(np.arange(18).reshape(6, 3))
    node = tree.nodes.new("SvO3PointCloudDownSampleNode")
    result, _ = node.process_data([[cloud], [2], [0.5], [[]]])
    assert len(result[0].points) == 3
    assert len(cloud.points) == 6
    print(f"Open3D {o3d.__version__}: {len(ids)} nodes instantiated; geometry smoke passed")
finally:
    bpy.data.node_groups.remove(tree)

# Each feature supplies an independent headless test module.
import runpy
from pathlib import Path
for test in sorted(Path(__file__).parent.glob("ci_feature_*.py")):
    print(f"Running {test.name}")
    runpy.run_path(str(test), run_name="__main__")
