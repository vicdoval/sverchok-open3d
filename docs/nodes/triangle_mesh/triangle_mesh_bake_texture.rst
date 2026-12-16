Triangle Mesh Bake Texture
==========================

Bakes per-vertex (interpolated) or per-face (constant) attributes into a
square UV texture using Open3D. A finite [0,1] UV atlas is required.
Supports vertex colors, positions/face centers, normals and custom data.
Custom Data is an array/list of one- or three-component vectors, one per
element of the selected domain. Size is 1–4096; Margin is in pixels;
Fill sets uncovered texels. Overlapping UV islands should be avoided.

Outputs a native Legacy Image and raw Float32 Pixels; vertex color
images are converted to UInt8 RGB, while other data images retain
Float32 values (not automatically normalized or encoded for display).
Set Albedo is opt-in and only applies to Vertex Color: it replaces the
texture table with the baked image and assigns all faces material ID 0
on an independent copy. Otherwise the mesh is passed through unchanged.
No arbitrary tensor attributes survive outside the operation.
