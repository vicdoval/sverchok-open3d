Triangle Mesh Object Viewer
===========================

Creates native Blender mesh objects directly from Open3D TriangleMesh data. One object per mesh, with a stable identity by slot, optional collection and material, and smooth-shading control. Uses NumPy and bulk foreach_set to write vertices, triangle loops and polygon offsets, without Python vertex/face lists. If the exact triangle topology is unchanged and the owned mesh data is not shared, coordinates and attributes are updated in place. Otherwise a new mesh datablock is assigned to the existing object; transforms and modifiers remain on the object.

Transfers vertex RGB into the point-domain Color attribute, triangle UVs into UVMap, vertex and face normals into normal_o3d and face_normal_o3d vector attributes (not custom shading normals), and original material IDs into material_id_o3d. Valid material IDs also select existing Blender material slots; missing slots fall back to zero. Does not import Open3D texture images or generate materials. Source geometry is unchanged. Generated objects are owned by the node; disconnecting or reducing its input removes obsolete owned objects, while deleting the node detaches and retains the current objects. Blender stores geometry at Float32 precision. Tested headless on Blender 4.5; interactive appearance remains to be verified.

New viewers use Sverchok's scene name generator and visualization theme color. The first object uses the base name; additional objects use .001, .002 and so on. Duplicating a viewer creates a new name and ownership identifier.
