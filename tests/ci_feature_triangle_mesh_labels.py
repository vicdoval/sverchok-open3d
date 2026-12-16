"""All Triangle Mesh node labels use the family prefix in Blender search."""
import bpy
from sverchok_open3d.nodes_index import nodes_index

def ids(config):
    if isinstance(config, dict):
        for value in config.values():
            yield from ids(value)
    elif isinstance(config,list):
        for value in config:
            yield from ids(value)
    elif isinstance(config,tuple) and len(config)==2:
        if config[0].startswith('triangle_mesh.'):
            yield config[1]

tree=bpy.data.node_groups.new('Triangle Mesh naming CI','SverchCustomTreeType')
try:
    node_ids=list(ids(nodes_index()))
    assert len(node_ids)==43, node_ids
    for node_id in node_ids:
        node=tree.nodes.new(node_id)
        assert node.bl_label.startswith('Triangle Mesh '), (node_id,node.bl_label)
        tree.nodes.remove(node)
finally:
    bpy.data.node_groups.remove(tree)
