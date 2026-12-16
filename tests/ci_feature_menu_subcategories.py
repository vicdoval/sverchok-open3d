"""Check menu groups, unique nodes, search category lookup and menu registration."""
import bpy
from sverchok.ui.nodeview_space_menu import get_add_node_menu, Category, AddNode
from sverchok_open3d.nodes_index import nodes_index

root = nodes_index()[0]['Open 3D']
families = {k:v for entry in root if isinstance(entry,dict) for k,v in entry.items()}

def ids(items):
    for entry in items:
        if isinstance(entry,dict):
            for children in entry.values():
                yield from ids(children)
        elif isinstance(entry,tuple) and len(entry)==2:
            yield entry[1]

all_ids=list(ids(root))
assert len(all_ids)==len(set(all_ids))==92
expected={
    'Point Cloud': (29,5,["Cloud Processing","Cloud Normals and Features","Cloud Segmentation and Geometry","Cloud Spatial Queries","Cloud Registration"]),
    'Triangle Mesh': (52,4,["Mesh Creation and Conversion","Mesh Editing and Remeshing","Mesh Topology and Selection","Mesh Analysis","Mesh Spatial Queries","Mesh Colors UV and Textures"]),
}
menu=get_add_node_menu()
addon=next(c for c in menu if isinstance(c,Category) and c.name=='Open 3D')
for family,(count,direct_count,names) in expected.items():
    config=families[family]
    assert len(list(ids(config)))==count
    category=next(c for c in addon if isinstance(c,Category) and c.name==family)
    direct=[item for item in category if isinstance(item,AddNode)]
    assert len(direct)==direct_count
    submenus=[item for item in category if isinstance(item,Category)]
    assert [item.name for item in submenus]==names
    for submenu in submenus:
        assert submenu.is_registered
        assert all(isinstance(item,AddNode) for item in submenu)
        for item in submenu:
            assert addon.get_category(item.bl_idname) is submenu
            assert bpy.types.Node.bl_rna_get_subclass_py(item.bl_idname) is not None
# The core uses menu names to derive global Blender RNA menu class names.
names=[c.menu_cls.__name__ for c in menu.walk_categories()]
for c in addon.walk_categories():
    assert names.count(c.menu_cls.__name__)==1,c.name
print('Open3D menu: all 92 unique nodes, 11 submenus and direct I/O verified')
