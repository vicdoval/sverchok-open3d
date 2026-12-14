"""Viewer conventions shared with Sverchok's native visualization nodes."""
import bpy
from sverchok.ui.color_def import get_color, default_theme


def viewer_color():
    # Use the same theme category as the core viewers, not a hardcoded orange.
    color = get_color('SvMeshViewer')
    if color is not None and color is not False:
        return color
    addon = bpy.context.preferences.addons.get('sverchok')
    return addon.preferences.color_viz if addon else default_theme['Viz']


def new_object_name():
    return bpy.context.scene.sv_object_names.get_available_name()


def slot_name(base, index):
    return base if index == 0 else f'{base}.{index:03d}'


def detach_objects(objects, owner_key, slot_key, owner):
    """Leave native objects in the scene but stop treating them as viewer output."""
    for obj in objects:
        if owner_key in obj:
            del obj[owner_key]
        if slot_key in obj:
            del obj[slot_key]
        if obj.data.get(owner_key) == owner:
            del obj.data[owner_key]
