Mesh Spatial Query and Raycast
==============================

Spatial Query computes unsigned distance, signed distance, occupancy or nearest surface points. Signed distance and occupancy require watertight meshes without self-intersections. Negative distances indicate interior points.

Raycast takes origins and directions. Distance is the ray parameter (physical distance only for unit directions). Misses have infinite distance, NaN position and face index -1. UV contains triangle barycentric coordinates (u, v).

Both nodes batch queries using Open3D RaycastingScene and reuse scenes within one evaluation without mutating input meshes.

Reusable scenes
---------------

Mesh Raycasting Scene builds one acceleration structure per mesh. Switch Mesh Spatial Query and Mesh Raycast to Scene mode and connect the scene socket to both to avoid rebuilding it independently. Treat scenes as read-only snapshots, rebuilt when their upstream mesh changes. No persistent identity-based cache is maintained across evaluations. One mesh per scene preserves local face indices. The default Mesh mode remains compatible with existing graphs.
