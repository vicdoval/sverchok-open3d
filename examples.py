import bpy
from pathlib import Path
from sverchok.ui import sv_examples_menu as menu
import sverchok_open3d

EXAMPLES_PATH = Path(sverchok_open3d.__file__).parent / 'json_examples'
PROVIDER = 'Sverchok-Open3d'
LIBRARY = EXAMPLES_PATH / PROVIDER
submenu_classes = []


def register():
    # Current Sverchok indexes nested folders and owns its menu classes.
    # Older versions need explicit root and child menus.
    if not hasattr(menu, 'refresh_examples'):
        children = []
        for category in sorted(LIBRARY.iterdir()):
            if category.is_dir():
                cls = menu.make_submenu_classes(LIBRARY, category.name)
                # Namespace children to avoid collisions with other extensions.
                cls.bl_idname = 'SV_MT_Open3D_' + category.name.replace(' ', '_')
                bpy.utils.register_class(cls)
                submenu_classes.append(cls)
                children.append(cls)

        def draw_root(self, context):
            for cls in children:
                self.layout.menu(cls.bl_idname, text=cls.bl_label, icon='FILE_FOLDER')

        root = type('SV_MT_PyMenu_Sverchok_Open3d', (bpy.types.Menu,), {
            'bl_idname': 'SV_MT_PyMenu_Sverchok-Open3d',
            'bl_label': PROVIDER,
            'draw': draw_root,
        })
        bpy.utils.register_class(root)
        submenu_classes.append(root)
    menu.add_extra_examples(PROVIDER, EXAMPLES_PATH)


def unregister():
    menu.extra_examples.pop(PROVIDER, None)
    for cls in reversed(submenu_classes):
        bpy.utils.unregister_class(cls)
    submenu_classes.clear()
