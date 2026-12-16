Triangle Mesh UV Atlas
======================

Generates a UV atlas using Open3D's CPU tensor backend. The input must be
a nonempty manifold mesh. Size and Gutter are measured in pixels;
Max Stretch is between zero and one. Parallel Partitions controls chart
partitioning; Threads (extended settings) is zero for automatic selection.

The output is an independent Legacy mesh with new triangle-corner UVs.
Positions, triangles, normals, vertex colors, material IDs and texture
images are preserved. Existing texture images will not automatically
match the new UV layout; rebake them when needed.

Actual Stretch, Charts and Partitions report the native atlas statistics.

Open3D: `compute_uvatlas <https://www.open3d.org/docs/0.19.0/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.compute_uvatlas>`_.
