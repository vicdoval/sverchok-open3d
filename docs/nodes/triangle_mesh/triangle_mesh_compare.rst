Triangle Mesh Compare
=====================

Compares two finite triangle meshes with positive surface area in the same
coordinate system. **Samples** controls the number of surface samples per mesh.
**F-Score Radius** is the positive distance tolerance in model units.

**Chamfer Distance** is the sum of the two directional mean distances.
**Hausdorff Distance** is the largest sampled point-to-surface distance in
either direction (an estimate, not the exact Hausdorff distance).
**F-Score** is the harmonic mean of precision and recall, in percent (0–100).
Sampling can vary between evaluations. No alignment is performed.

Uses private geometry-only CPU tensors; source mesh geometry and attributes are
unchanged. Supports Open3D 0.19 and later.

Open3D: `compute_metrics <https://www.open3d.org/docs/release/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.compute_metrics>`_.
