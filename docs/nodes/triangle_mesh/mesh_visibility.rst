Triangle Mesh Visibility
========================

Tests line of sight between paired origins and targets using finite ray segments. Geometry beyond the target does not block the segment. Endpoint Tolerance is expressed in scene units: the ray starts that distance after the origin, and hits within that distance of the target are ignored. Segments no longer than twice the tolerance are considered visible. This is a geometric surface visibility test, not a lighting or solid-interior test. A segment wholly inside a closed mesh may be visible if it does not cross a surface.

Outputs visibility, first blocker position and physical distance from origin, mesh index and local triangle index. Visible segments have NaN blocker position, infinite distance and indices -1. Mesh mode builds a scene; Scene mode reuses a snapshot, including multiple meshes. Origins and targets follow list matching. Open3D uses Float32 ray coordinates, so tolerances must account for coordinate scale.
