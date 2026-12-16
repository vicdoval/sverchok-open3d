Triangle Mesh Convex Hull
=========================

Computes the 3D convex envelope of the input mesh vertices using Open3D.
Requires at least four finite, noncoplanar vertices; coplanar inputs are rejected.

**Hull** is a new Legacy Triangle Mesh. **Vertex Indices** maps each hull
vertex to its source vertex. Vertex colors are copied if present; original
face UVs, face normals, material IDs and textures are not transferred because
the hull has new topology. Input geometry is unchanged.

Open3D: `compute_convex_hull <https://www.open3d.org/docs/release/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.compute_convex_hull>`_.
