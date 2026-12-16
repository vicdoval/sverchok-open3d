Triangle Mesh Spatial Query and Raycast
=======================================

Spatial Query computes unsigned distance, signed distance, occupancy or nearest surface points. Signed distance and occupancy require watertight meshes without self-intersections. Negative distances indicate interior points.

Raycast takes origins and directions. Distance is the ray parameter (physical distance only for unit directions). Misses have infinite distance, NaN position and face index -1. UV contains triangle barycentric coordinates (u, v).

Both nodes batch queries using Open3D RaycastingScene and reuse scenes within one evaluation without mutating input meshes.

Reusable scenes
---------------

Triangle Mesh Raycasting Scene offers Individual (one scene per mesh, the default) and Combined (one scene per list of meshes, preserving nested input groups). Switch Triangle Mesh Spatial Query and Triangle Mesh Raycast to Scene mode and connect the scene socket to both to avoid rebuilding it independently. Treat scenes as read-only snapshots, rebuilt when their upstream mesh changes. No persistent identity-based cache is maintained across evaluations. Mesh Index is zero-based within each combined group; Face Index is local to the hit mesh, not a global concatenated face index. Individual scenes and direct Mesh mode report Mesh Index 0 on hits. Ray misses report -1 for both indices. Closest Point mode also reports Mesh Index. Empty meshes are rejected rather than silently shifting indices. Signed Distance and Occupancy use intersection parity: input meshes should be watertight and non-intersecting; overlapping solids do not in general behave like a Boolean union. The default Mesh mode remains compatible with existing graphs.

Spatial kernels require finite Float32 coordinates and valid triangle indices. Invalid mesh geometry, nonfinite or overflowing queries, and ray directions that become zero in Float32 are rejected before reaching the native backend. Float32 precision limits still apply to spatial results.
