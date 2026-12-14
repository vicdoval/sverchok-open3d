import bpy
from sverchok_open3d.utils.node_icons import NODE_ICONS
from sverchok.ui import sv_icons
from pathlib import Path
from sverchok_open3d.icons import SvO3IconProvider
from sverchok_open3d.nodes_index import nodes_index

def ids(config):
    if isinstance(config,dict):
        for v in config.values():
            yield from ids(v)
    elif isinstance(config,list):
        for v in config:
            yield from ids(v)
    elif isinstance(config,tuple) and len(config)==2:
        yield config[1]

assert set(ids(nodes_index()))==set(NODE_ICONS)
icons={item.identifier for item in bpy.types.UILayout.bl_rna.functions['label'].parameters['icon'].enum_items}
sv_icons.load_custom_icons()
previews=sv_icons._icon_collection['main']
custom_paths=dict(SvO3IconProvider().get_icons())
core_icons=Path(sv_icons.__file__).parent/'icons'
for node_id,spec in NODE_ICONS.items():
    cls=bpy.types.Node.bl_rna_get_subclass_py(node_id)
    blender,_,custom=spec.partition(':')
    assert blender in icons,(node_id,blender)
    assert cls.bl_icon==blender and cls.sv_icon==custom,node_id
    if custom:
        # Headless Blender can assign icon_id=0 even to registered previews.
        # Validate the actual asset and registry, not a graphics-context ID.
        path=Path(custom_paths[custom]) if custom in custom_paths else core_icons/(custom.lower()+'.png')
        assert path.is_file(),(node_id,custom,path)
        assert custom in previews,(node_id,custom)
        if not bpy.app.background:
            assert sv_icons.custom_icon(custom)>0,(node_id,custom)
assert len({spec.split(':')[0] for spec in NODE_ICONS.values()})>=35
print('Semantic icons:',len(NODE_ICONS),'nodes,',len(set(NODE_ICONS.values())),'distinct icon assignments')
