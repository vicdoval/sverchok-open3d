Triangle Mesh Crop
==================

Selects original triangles whose three vertices are inside an axis-aligned
or oriented box. Center and full positive Size define the box; Rotation
is XYZ Euler angles in degrees in oriented mode.

This is whole-face selection (like the Legacy crop operation), not a
geometric clip: faces crossing the box boundary are discarded, and no
caps are generated. Face Indices map retained triangles to the source.
Vertices are compacted, and vertex normals/colors, triangle normals, UVs,
material IDs and texture table are preserved for nonempty results.
Empty results return an empty Legacy mesh and empty indices.

Uses Open3D bounding-box point selection and the same attribute-preserving
extraction helper as Triangle Mesh Separate Loose.
