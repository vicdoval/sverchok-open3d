# Development changelog (unreleased)

## Added

43 new nodes, three new specialized sockets (Raycasting Scene, Point Cloud Spatial Index and Voxel Grid), native Blender point cloud and mesh viewers, four tested JSON examples and extensive headless geometry coverage. See the node documentation for the full feature catalog.

## Changed and fixed

- Geometry joins retain matching normals, colors, UVs and material IDs, including mixed attribute availability.
- Correct triangle area calculation and zero-length normals.
- Mask selection handles numeric booleans, empty lists, repeat-last matching and index validation.
- Transform preserves Float64 coordinates and updates affine point attributes; arbitrary point deformations invalidate stale normals/covariances.
- Native viewers preserve ownership and materials, avoid writes to shared data and clean newly created objects after errors.
- Spatial queries reject invalid triangle indices and nonfinite/overflowing Float32 inputs.
- Reconstruction preserves source clouds and returns Poisson density values aligned with retained vertices.
- Simplification, subdivision and cloud filters validate parameters and handle empty inputs.
- Packed edge extraction, compact separate loose extraction, batched ray-hit formatting, cached slice offsets, point preview and KNN formatting optimizations.

## Compatibility

Headless Blender 4.5.10 tests with Open3D 0.19 and 0.20. Native point cloud smoothing requires 0.20. GPU rendering and additional Blender/platform combinations are not yet certified. No release number has been assigned.

See [release validation](docs/release_validation.md) for the remaining checks.
