Point Cloud Object Viewer
=========================

Creates one real Blender PointCloud object per Open3D cloud, with point-domain position, radius, Color (RGBA) and optional normal_o3d attributes. The Objects socket returns native Blender objects. Choose a uniform radius in scene units, fallback color, optional collection and material. A material can read the Color attribute; appearance depends on Blender's renderer and shading settings. No mesh vertices or instanced spheres are generated.

Objects are updated by stable node ownership and slot, preserving object identity and transforms when count changes. Same-size updates write attributes in place where the data is not shared. The Blender 4.5 Python API lacks a public point allocation method, so count changes use a temporary Geometry Nodes Points object and copy its evaluated point data, then remove temporary resources. No operator context override is required. This is a first implementation for Blender 4.5 LTS; check compatibility on other versions. Disabling the node hides its objects in the viewport; removing the node leaves its generated objects as independent Blender objects. Disconnecting or reducing the input removes obsolete objects. Objects remain linked to the node until it is deleted; duplicate them independently if editing while the viewer is live.

Optional Radius and Colors sockets override the uniform radius and source RGB with per-point values. Lists are matched to clouds by repeat-last, and each per-cloud list is matched to its points by repeat-last or truncation. Empty groups fall back to the original settings. RGB gets alpha 1; RGBA preserves alpha in the stored attribute. Negative radii and nonfinite overrides are rejected.

New viewers use Sverchok's scene name generator and visualization theme color. The first object uses the base name; additional objects use .001, .002 and so on. Duplicating a viewer creates a new name and ownership identifier.
