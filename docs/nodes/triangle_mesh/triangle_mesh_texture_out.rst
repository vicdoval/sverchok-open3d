Triangle Mesh Texture Out
=========================

Extracts the texture table as independent Legacy Image objects and NumPy
pixel arrays, grouped by source mesh. Width, Height and Channels are
reported for each image. Pixel order is the native Open3D image order
(top row first), with original dtype and value range. Empty tables
produce empty lists. Images and arrays can be used without creating
Blender image datablocks. No source geometry is changed.
