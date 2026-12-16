Triangle Mesh Primitives
========================

Creates tetrahedra, octahedra, icosahedra and Mobius strips in Open3D.
The first three accept Radius and optional Create UV Map. Mobius accepts
radius, strip width, length/width subdivisions, twists, flatness and scale;
it is an open surface. The node caps the subdivision product at two million.
Outputs Legacy Triangle Mesh objects. Other standard primitives can be
created using existing Sverchok nodes and Triangle Mesh In.

Open3D: `TriangleMesh factories <https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.TriangleMesh.html>`_.
