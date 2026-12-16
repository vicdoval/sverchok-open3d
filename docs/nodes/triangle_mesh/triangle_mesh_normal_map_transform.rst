Triangle Mesh Normal Map Transform
==================================

Converts between world-space and tangent-space normal maps using native
Open3D tangent calculation and transform_normal_map. Requires a build
providing both functions (0.20 or newer), valid triangle UVs, and a
square RGB image (up to 4096 pixels per side). Image / Path accepts
an Open3D Legacy Image or a path. Input UInt8 RGB encodes [-1,1] as
[0,255]; Float32 RGB uses signed [-1,1] components directly.
Output is an independent UInt8 RGB image and NumPy pixels.

The normal map must correspond to the same UV atlas. No material is
updated and no public tensor attributes are introduced.
