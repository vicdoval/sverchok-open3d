Mesh Slice Planes
=================

Extract parallel sections using Open3D tensor TriangleMesh.slice_plane. Point defines the reference plane, Normal is normalized internally, and Offsets are signed physical distances along that normal. Each offset returns its own vertex and edge lists, even if it misses the mesh. Repeated and unordered offsets preserve their input order. Edges index vertices local to each section. Sections are line networks, not ordered polylines or filled polygons. Coplanar triangles and vertex tangencies follow the Open3D backend's conventions. Output NumPy preserves array shapes on empty sections. The input mesh is unchanged.

The mesh is converted once per group. Currently each plane is evaluated independently to preserve section identity; this is not yet a multi-plane throughput benchmark.
