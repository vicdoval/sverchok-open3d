"""Run last: verify add-on disable/enable does not leave duplicate registrations."""
import bpy
from sverchok.ui.nodeview_space_menu import get_add_node_menu
from sverchok.ui import sv_icons
from sverchok.ui.sv_examples_menu import extra_examples
from sverchok_open3d.nodes_index import nodes_index

def ids(config):
    if isinstance(config,dict):
        for value in config.values():
            yield from ids(value)
    elif isinstance(config,list):
        for value in config:
            yield from ids(value)
    elif isinstance(config,tuple) and len(config)==2:
        yield config[1]

node_ids=list(ids(nodes_index()))
assert len(node_ids)==74

def categories():
    return [c for c in get_add_node_menu() if getattr(c,'name',None)=='Open 3D']

for _ in range(2):
    assert len(categories())==1
    assert 'Sverchok-Open3d' in extra_examples
    assert 'sverchok_open3d' in sv_icons._icon_providers
    bpy.ops.preferences.addon_disable(module='sverchok_open3d')
    assert 'sverchok_open3d' not in bpy.context.preferences.addons
    assert not categories()
    assert 'Sverchok-Open3d' not in extra_examples
    assert 'sverchok_open3d' not in sv_icons._icon_providers
    assert all(bpy.types.Node.bl_rna_get_subclass_py(i) is None for i in node_ids)
    bpy.ops.preferences.addon_enable(module='sverchok_open3d')
    assert 'sverchok_open3d' in bpy.context.preferences.addons
    tree=bpy.data.node_groups.new('Re-enable CI','SverchCustomTreeType')
    try:
        for i in node_ids:
            node=tree.nodes.new(i)
            assert node.bl_idname==i
    finally:
        bpy.data.node_groups.remove(tree)
assert len(categories())==1
print('Addon registration lifecycle: two disable/enable cycles passed')
