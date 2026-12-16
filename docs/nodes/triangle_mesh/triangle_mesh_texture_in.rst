Triangle Mesh Texture In
========================

Replaces the Legacy mesh texture table with one ordered list of images
per mesh. The Images / Paths socket accepts Open3D Legacy Image objects
(such as Texture Out, Bake Texture or Project Images outputs) or image
file paths. Native image objects travel through ordinary Sverchok data
sockets, not a new mesh socket. Images are copied.

Requires existing triangle UVs when setting a nonempty texture table.
Existing material IDs must be valid zero-based indices into the new table.
With one image and no IDs, all faces receive ID zero. Multiple images
require existing IDs. An empty table clears textures but preserves IDs.
No Blender image datablocks are created.
