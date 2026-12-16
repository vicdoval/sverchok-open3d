Triangle Mesh Raycast All Intersections
=======================================

Returns every Open3D surface intersection per ray, sorted by increasing ray parameter. Distance is a ray parameter; normalize directions for physical distances. Outputs preserve one list per ray including empty lists for misses. Count is the number of hits. Face Indices are local to the hit mesh, and Mesh Indices identify the original mesh in a combined scene. UV contains triangle barycentric coordinates.

When only Count is connected, the node calls count_intersections instead of materializing full hit records. All-hit queries may consume substantial memory for complex geometry. Coincident surfaces and grazing rays follow Open3D intersection semantics; counts are not guaranteed to represent solid entry/exit pairs.

All-hit output formatting sorts hits in a single batch by ray and distance, preserving stable ties and empty ray entries. NumPy outputs are nonoverlapping views into per-output buffers; list outputs are converted once per buffer. The count-only native path remains unchanged. This optimizes formatting rather than Open3D's intersection kernel.
