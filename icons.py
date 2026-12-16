
import os
import glob

from sverchok.ui import sv_icons
from sverchok.ui.sv_icons import register_custom_icon_provider

class SvO3IconProvider(object):
    def __init__(self):
        pass

    def get_icons(self):
        icons_dir = os.path.join(os.path.dirname(__file__), "icons")
        icon_pattern = "sv_o3_*.png"
        icon_path = os.path.join(icons_dir, icon_pattern)
        icon_files = [os.path.basename(x) for x in glob.glob(icon_path)]

        for icon_file in icon_files:
            icon_name = os.path.splitext(icon_file)[0]
            icon_id = icon_name.upper()
            yield icon_id, os.path.join(icons_dir, icon_file)

def register():
    register_custom_icon_provider("sverchok_open3d", SvO3IconProvider())

def unregister():
    # The pinned Sverchok API has registration but no public removal function.
    # Limit cleanup to our own provider and unique icon IDs.
    providers = getattr(sv_icons,'_icon_providers',{})
    record = providers.pop('sverchok_open3d',None)
    previews = getattr(sv_icons,'_icon_collection',{}).get('main')
    if record is not None and previews is not None:
        for icon_id,_ in record.provider.get_icons():
            if icon_id in previews:
                del previews[icon_id]
