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

- Addon activation/deactivation and persistent native viewers validated across fresh Blender processes.

## Compatibility

Headless tests passed on Blender 4.5.10 and 5.0.1 with Open3D 0.19 and 0.20, and Blender 5.2.1 and 5.3.0 with Open3D 0.20. Native point cloud smoothing requires 0.20. GPU rendering and untested platforms remain unverified. No release number has been assigned.

See [release validation](docs/release_validation.md) for the remaining checks.
