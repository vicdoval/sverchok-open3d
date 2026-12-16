Sverchok-Open3D
================

Sverchok-Open3D exposes Open3D geometry and processing operations as Sverchok
nodes. The addon currently works with Open3D legacy ``PointCloud`` and
``TriangleMesh`` geometry objects, sparse ``VoxelGrid`` objects and reusable
``RaycastingScene`` snapshots.

The pages below describe the Sverchok-facing behavior of each node and link to
the corresponding Open3D API documentation.

.. toctree::
   :maxdepth: 2
   :caption: Utilities

   nodes/utils/o3d_import
   nodes/utils/o3d_export
   nodes/utils/o3d_transform
   nodes/utils/voxel_grid

.. toctree::
   :maxdepth: 2
   :caption: Point Cloud

   nodes/point_cloud/point_cloud_in
   nodes/point_cloud/point_cloud_object_in
   nodes/point_cloud/point_cloud_out
   nodes/point_cloud/point_cloud_draw_viewer
   nodes/point_cloud/point_cloud_object_viewer
   nodes/point_cloud/point_cloud_downsample
   nodes/point_cloud/point_cloud_mask
   nodes/point_cloud/point_cloud_crop
   nodes/point_cloud/point_cloud_join
   nodes/point_cloud/point_cloud_calc_normals
   nodes/point_cloud/point_cloud_orient_normals
   nodes/point_cloud/point_cloud_outlier_removal
   nodes/point_cloud/point_cloud_smooth
   nodes/point_cloud/point_cloud_analysis
   nodes/point_cloud/point_cloud_spatial_index
   nodes/point_cloud/point_cloud_neighbors
   nodes/point_cloud/point_cloud_local_features
   nodes/point_cloud/point_cloud_density
   nodes/point_cloud/point_cloud_fpfh
   nodes/point_cloud/point_cloud_feature_matching
   nodes/point_cloud/point_cloud_correspondence_registration
   nodes/point_cloud/point_cloud_registration
   nodes/point_cloud/point_cloud_advanced
   nodes/point_cloud/point_cloud_global_registration

.. toctree::
   :maxdepth: 2
   :caption: Triangle Mesh

   nodes/triangle_mesh/triangle_mesh_in
   nodes/triangle_mesh/triangle_mesh_out
   nodes/triangle_mesh/triangle_mesh_object_viewer
   nodes/triangle_mesh/triangle_mesh_draw_viewer
   nodes/triangle_mesh/triangle_mesh_from_point_cloud
   nodes/triangle_mesh/triangle_mesh_sampling
   nodes/triangle_mesh/triangle_mesh_simplify
   nodes/triangle_mesh/triangle_mesh_subdivide
   nodes/triangle_mesh/triangle_mesh_poke
   nodes/triangle_mesh/triangle_mesh_smooth
   nodes/triangle_mesh/triangle_mesh_sharpen
   nodes/triangle_mesh/triangle_mesh_deform_as_rigid
   nodes/triangle_mesh/triangle_mesh_mask
   nodes/triangle_mesh/triangle_mesh_separate
   nodes/triangle_mesh/triangle_mesh_join
   nodes/triangle_mesh/triangle_mesh_intersect
   nodes/triangle_mesh/triangle_mesh_self_intersect
   nodes/triangle_mesh/triangle_mesh_clean
   nodes/triangle_mesh/mesh_spatial_fields
   nodes/triangle_mesh/mesh_spatial_query
   nodes/triangle_mesh/mesh_thickness
   nodes/triangle_mesh/mesh_visibility
   nodes/triangle_mesh/mesh_raycast_all
   nodes/triangle_mesh/mesh_operations
   nodes/triangle_mesh/mesh_analysis
   nodes/triangle_mesh/triangle_mesh_bounding_ellipsoid
   nodes/triangle_mesh/triangle_mesh_normal_map_transform
   nodes/triangle_mesh/triangle_mesh_tangent_space
   nodes/triangle_mesh/triangle_mesh_ambient_occlusion
   nodes/triangle_mesh/triangle_mesh_project_images
   nodes/triangle_mesh/triangle_mesh_bake_texture
   nodes/triangle_mesh/triangle_mesh_texture_out
   nodes/triangle_mesh/triangle_mesh_texture_in
   nodes/triangle_mesh/triangle_mesh_paint
   nodes/triangle_mesh/triangle_mesh_normals
   nodes/triangle_mesh/triangle_mesh_isosurface
   nodes/triangle_mesh/triangle_mesh_primitives
   nodes/triangle_mesh/triangle_mesh_text
   nodes/triangle_mesh/triangle_mesh_crop
   nodes/triangle_mesh/triangle_mesh_bounding_box
   nodes/triangle_mesh/triangle_mesh_extrude
   nodes/triangle_mesh/triangle_mesh_uv_atlas
   nodes/triangle_mesh/triangle_mesh_adjacency
   nodes/triangle_mesh/triangle_mesh_partition
   nodes/triangle_mesh/triangle_mesh_compare
   nodes/triangle_mesh/triangle_mesh_convex_hull
   nodes/triangle_mesh/mesh_slice

Open3D
------

The upstream Open3D documentation is available at
`open3d.org/docs/latest <https://www.open3d.org/docs/latest/>`_.
