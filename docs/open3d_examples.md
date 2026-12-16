# Open3D examples

Open **Examples → Sverchok-Open3d** to find the three categories.

Thirty-eight self-contained examples, organized by workflow. New graphs use the normal Blender node names and explanatory frames, rather than renaming individual nodes. Toggle overlapping comparison viewers to inspect alternatives. No external scan files are needed. Six Point Cloud examples use the bundled [Valencia LiDAR scan](../example_data/LICENSE.md); the others retain synthetic inputs for controlled comparisons.

**Data attribution:** Obra derivada de LiDAR-PNOA-cob3 2022-2025 CC-BY 4.0 [scne.es](https://www.scne.es/). See [source, license and modifications](../example_data/LICENSE.md).

## TriangleMesh

- [text_extrusion_and_normals](../json_examples/Sverchok-Open3d/TriangleMesh/text_extrusion_and_normals.json): Generate planar text, extrude it into a solid and compute normals; compare the shaded result with the input outline.
- [convex_hull_and_bounding_boxes](../json_examples/Sverchok-Open3d/TriangleMesh/convex_hull_and_bounding_boxes.json): Enclose concave extruded text in a convex hull and compare oriented and axis-aligned bounding boxes.
- [separate_loose_and_join](../json_examples/Sverchok-Open3d/TriangleMesh/separate_loose_and_join.json): Separate disconnected text letters, inspect original face indices and join the components back into a single mesh.
- [mesh_partition_and_adjacency](../json_examples/Sverchok-Open3d/TriangleMesh/mesh_partition_and_adjacency.json): Subdivide a closed icosahedron, partition it spatially and examine per-vertex neighbor degree and partition face counts.
- [crop_and_clip](../json_examples/Sverchok-Open3d/TriangleMesh/crop_and_clip.json): Compare complete-face selection inside a bounding box against plane clipping that splits crossing triangles.
- [decimation_and_surface_error](../json_examples/Sverchok-Open3d/TriangleMesh/decimation_and_surface_error.json): Compare native Legacy and Tensor decimation on the same refined mesh and quantify approximation error.
- [triangle_mesh_roundtrip](../json_examples/Sverchok-Open3d/TriangleMesh/triangle_mesh_roundtrip.json): Convert a triangulated box to Open3D and return vertices, edges and triangles.
- [subdivision_loop_and_midpoint](../json_examples/Sverchok-Open3d/TriangleMesh/subdivision_loop_and_midpoint.json): Compare smoothing Loop subdivision with shape-preserving midpoint subdivision.
- [quadric_decimation](../json_examples/Sverchok-Open3d/TriangleMesh/quadric_decimation.json): Subdivide a box and reduce its triangle count with quadric decimation.
- [smooth_and_sharpen](../json_examples/Sverchok-Open3d/TriangleMesh/smooth_and_sharpen.json): Apply smoothing and sharpening to the same subdivided surface.
- [select_triangle_indices](../json_examples/Sverchok-Open3d/TriangleMesh/select_triangle_indices.json): Keep a contiguous range of triangle indices, or invert the selection.
- [mesh_slice_planes](../json_examples/Sverchok-Open3d/TriangleMesh/mesh_slice_planes.json): Slice the box at several offsets along the Z direction.
- [mesh_metrics](../json_examples/Sverchok-Open3d/TriangleMesh/mesh_metrics.json): Inspect surface area, enclosed volume and watertight status of a box.
- [clip_plane](../json_examples/Sverchok-Open3d/TriangleMesh/clip_plane.json): Split triangles into positive and negative half-spaces without caps.
- [sample_triangle_surface](../json_examples/Sverchok-Open3d/TriangleMesh/sample_triangle_surface.json): Sample a triangle surface as a colored-capable point cloud.
- [deform_as_rigid_as_possible_arc](../json_examples/Sverchok-Open3d/TriangleMesh/deform_as_rigid_as_possible_arc.json): As-rigid-as-possible deformation with constrained vertices.

## Point Cloud

- [uniform_and_voxel_downsample](../json_examples/Sverchok-Open3d/Point%20Cloud/uniform_and_voxel_downsample.json): Compare uniform index sampling with spatial voxel averaging.
- [estimate_and_orient_normals](../json_examples/Sverchok-Open3d/Point%20Cloud/estimate_and_orient_normals.json): Estimate and consistently orient normals on a real scan.
- [statistical_outlier_removal](../json_examples/Sverchok-Open3d/Point%20Cloud/statistical_outlier_removal.json): Compare inliers and outliers of the real Valencia scan.
- [dbscan_clusters](../json_examples/Sverchok-Open3d/Point%20Cloud/dbscan_clusters.json): Detect connected clusters using radius and minimum density.
- [ransac_plane_segmentation](../json_examples/Sverchok-Open3d/Point%20Cloud/ransac_plane_segmentation.json): Extract up to four reproducible dominant planes and compare colored inliers with the residual scan.
- [farthest_point_sampling](../json_examples/Sverchok-Open3d/Point%20Cloud/farthest_point_sampling.json): Select a spatially distributed subset of points.
- [nearest_neighbor_queries](../json_examples/Sverchok-Open3d/Point%20Cloud/nearest_neighbor_queries.json): Reuse a spatial index to query the nearest points to an independent grid.
- [convex_hull](../json_examples/Sverchok-Open3d/Point%20Cloud/convex_hull.json): Create a triangle mesh enclosing a three-dimensional point cloud.
- [point_cloud_density_and_radius](../json_examples/Sverchok-Open3d/Point%20Cloud/point_cloud_density_and_radius.json): Reuse an index and visualize local density using native point radius.
- [point_cloud_local_analysis](../json_examples/Sverchok-Open3d/Point%20Cloud/point_cloud_local_analysis.json): Share a spatial index for local PCA and density.

## Advanced workflows

- [signed_distance_to_isosurface](../json_examples/Sverchok-Open3d/Advanced%20workflows/signed_distance_to_isosurface.json): Convert a closed mesh to a signed-distance scalar field, extract a positive offset isosurface and compare it with the original.
- [uv_atlas_and_texture_roundtrip](../json_examples/Sverchok-Open3d/Advanced%20workflows/uv_atlas_and_texture_roundtrip.json): Create UVs, bake vertex color to an image, assign the image to the original UV-mapped mesh and inspect texture dimensions.
- [surface_vs_solid_voxelization](../json_examples/Sverchok-Open3d/Advanced%20workflows/surface_vs_solid_voxelization.json): Compare surface-shell and interior-filled grids from the same closed mesh.
- [voxel_dilation_and_erosion](../json_examples/Sverchok-Open3d/Advanced%20workflows/voxel_dilation_and_erosion.json): Apply dilation or erosion on a shared solid voxel lattice.
- [directional_thickness](../json_examples/Sverchok-Open3d/Advanced%20workflows/directional_thickness.json): Measure the first chord of a solid using a shared raycasting scene.
- [all_ray_intersections](../json_examples/Sverchok-Open3d/Advanced%20workflows/all_ray_intersections.json): Inspect all entry and exit hits per ray, with stable per-ray ordering.
- [icp_alignment](../json_examples/Sverchok-Open3d/Advanced%20workflows/icp_alignment.json): Align a synthetically displaced point cloud and inspect fitness/RMSE.
- [poisson_reconstruction_from_samples](../json_examples/Sverchok-Open3d/Advanced%20workflows/poisson_reconstruction_from_samples.json): Reconstruct a surface from sampled oriented normals and inspect vertex density.
- [random_surface](../json_examples/Sverchok-Open3d/Advanced%20workflows/random_surface.json): Original random surface reconstruction and field deformation.
- [smooth_remesh](../json_examples/Sverchok-Open3d/Advanced%20workflows/smooth_remesh.json): Original sampling, reconstruction and remeshing workflow.
- [mesh_raycasting_and_distance](../json_examples/Sverchok-Open3d/Advanced%20workflows/mesh_raycasting_and_distance.json): Share one raycasting scene between ray and distance queries.
- [solid_voxel_surface](../json_examples/Sverchok-Open3d/Advanced%20workflows/solid_voxel_surface.json): Compare unit voxel faces and greedy surface reconstruction.

The CI imports each example. Newly authored workflows are evaluated through real Sverchok socket links; the three original legacy examples are retained for import checks. GPU appearance and the node editor layout still require manual review.

The eight additional Triangle Mesh examples use synthetic inputs for fast, reproducible evaluation. Screenshots are intentionally deferred until visual review in Blender. More complex field and texture pipelines remain under Advanced workflows.
