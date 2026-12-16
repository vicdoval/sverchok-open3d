Triangle Mesh Normals
=====================

Computes vertex and face normals, vertex normals only, face normals only,
or normalizes existing normals on an independent Legacy mesh. Normalized
controls unit length for the compute modes. Vertex-only mode preserves the
original face normals. Face-only mode preserves vertex normals. It does not
change triangle winding; use Triangle Mesh Clean to orient triangles.

Outputs the updated mesh and vertex/face normal arrays (optional NumPy).
Topology, UVs, colors, material IDs and textures are preserved.

Open3D: `TriangleMesh <https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.TriangleMesh.html>`_.
