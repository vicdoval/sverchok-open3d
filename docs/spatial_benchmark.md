# Spatial query benchmark

Run in Blender with Open3D installed: `blender -b --factory-startup --python-exit-code 1 --python tests/benchmark_spatial.py`.

The benchmark uses identical triangulated spheres, a seeded query generator, 3 warm median timings, and verifies distances and ray hit/miss agreement. Build times include mesh conversion from NumPy/legacy Open3D inputs and a first query to trigger lazy acceleration. Query times include conversion from NumPy arrays and output allocation, but exclude scene construction. Blender BVHTree uses its per-query Python interface; Open3D uses its batched CPU interface with four explicit threads. This compares practical batch workflows, not isolated single-threaded kernel performance. CI timings depend on runner hardware and are not regression thresholds. Results are saved as JSON in the workflow artifact.
