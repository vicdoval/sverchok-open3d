Triangle Mesh Adjacency
=======================

Computes edge-connected vertex adjacency using Open3D.
**Vertex Neighbors** contains a sorted list of neighboring vertex indices
for each source vertex. **Degree** contains the corresponding neighbor counts.
Isolated vertices have an empty neighbor list and degree zero. The input mesh
and its adjacency cache remain unchanged.

Open3D: `compute_adjacency_list <https://www.open3d.org/docs/release/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.compute_adjacency_list>`_.
