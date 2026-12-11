# Open3D examples

Find these graphs in Sverchok's Open3d examples menu. No external scan files are required.

- **point_cloud_density_and_radius**: generate a noisy grid, reuse an index and visualize the K-neighbor radius on native Blender points. Radius equals neighborhood radius here for illustration, so points may overlap; change K or disconnect Radius to use the viewer's smaller constant radius. Draw Viewer is disabled initially to avoid overlapping previews.
- **point_cloud_local_analysis**: share one index between PCA and density, inspect planarity, roughness and density with Stethoscope nodes, preview points with Draw Viewer.

The CI imports each graph using Sverchok's JSON importer and processes the computational nodes with linked sockets. Interactive layout and rendering require visual review.
