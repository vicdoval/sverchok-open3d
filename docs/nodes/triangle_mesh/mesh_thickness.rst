Triangle Mesh Thickness
=======================

Measures the first directional chord through the first hit mesh. Rays must start outside all solids, and meshes should be closed, consistently oriented and free of self-intersections. Directions are normalized so thickness is in scene units. The first distinct subsequent hit on the same mesh is the exit; hits on other meshes are ignored. This is not a minimum wall thickness calculation, nor the total length of all solid intervals. Grazing, coincident surfaces, open meshes and origins inside solids can give invalid or misleading measurements; Valid only indicates a pair was found, not that these assumptions hold.

Outputs validity, thickness, entry and exit points, source mesh index and local triangle indices. Invalid rays return NaN and -1. Hit Tolerance excludes near-origin hits and merges near-coincident parameters; it must be small relative to wall thickness. Mesh mode builds a scene; Scene mode reuses a snapshot. All-hit records are materialized and sorted in a vectorized batch by ray and distance, so very large queries may require significant memory. Stable tie order and the original first-distinct-hit rule are preserved.

The batched implementation uses temporary arrays proportional to the number of intersections and rays; split very large input batches if memory is constrained.
