Advanced Point Cloud Operations
===============================

Convex Hull returns a triangle mesh and original point indices corresponding to its vertices. Requires a nondegenerate 3D cloud; Joggle Input permits Qhull to perturb degenerate input.

Hidden Point Removal estimates visibility from a camera point using spherical projection. Radius is scene dependent and should exceed the camera-to-cloud extent. Returns the visible subset, original indices and the visibility hull. It is an approximation, not an exact occlusion test.

Farthest Sampling greedily chooses spatially distributed points using Open3D. Count is clamped to cloud size; Start Index selects the initial sample for a strict subset. Output order is not guaranteed to follow selection order. Input clouds are not modified.

API: https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.PointCloud.html
