Triangle Mesh Ambient Occlusion
================================

Requires Open3D 0.20 or newer (checked at execution). Bakes a grayscale
occlusion image from a UV-mapped mesh using the native CPU ray-cast
method. Size is 1–4096, Rays is the number per texel and Max Distance
is in model units (zero means unlimited). The size squared times ray
count is capped at 268435456.

Image and Pixels outputs represent the grayscale result (0 occluded,
255 exposed). The AO map is deliberately separate from Legacy albedo;
no material or source geometry is changed.
