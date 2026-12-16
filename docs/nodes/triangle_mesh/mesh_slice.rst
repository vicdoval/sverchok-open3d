Triangle Mesh Slice Planes
==========================

Extract parallel sections using Open3D tensor TriangleMesh.slice_plane. Point defines the reference plane, Normal is normalized internally, and Offsets are signed physical distances along that normal. Each offset returns its own vertex and edge lists, even if it misses the mesh. Repeated and unordered offsets preserve their input order. Edges index vertices local to each section. Sections are line networks, not ordered polylines or filled polygons. Coplanar triangles and vertex tangencies follow the Open3D backend's conventions. Output NumPy preserves array shapes on empty sections. The input mesh is unchanged.

The mesh is converted lazily, once per group. Distinct in-range planes are evaluated independently to preserve section identity. Clearly exterior planes are rejected conservatively using a projected bounding box; repeated offsets reuse a section within the evaluation, returning independent arrays. Planes close to a bounding limit still use the native slicer. This is most beneficial for repeated offsets or ranges containing many empty sections, not a general acceleration of distinct intersecting planes.
