Mesh Spatial Query and Raycast
==============================

Spatial Query computes unsigned distance, signed distance, occupancy or nearest surface points. Signed distance and occupancy require watertight meshes without self-intersections. Negative distances indicate interior points.

Raycast takes origins and directions. Distance is the ray parameter (physical distance only for unit directions). Misses have infinite distance, NaN position and face index -1. UV contains triangle barycentric coordinates (u, v).

Both nodes batch queries using Open3D RaycastingScene and reuse scenes within one evaluation without mutating input meshes.
