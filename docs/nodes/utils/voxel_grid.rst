Voxel Grid
==========

Voxelize creates sparse occupied cells from triangle surfaces or point clouds. It does not fill the interior of a closed mesh. Voxel Size is a positive cell edge length in scene units. Grid origin is chosen by Open3D, so grids built independently do not necessarily align.

Voxel Grid Out exposes centers, integer cell indices, colors (RGBA), origin and voxel size. The cells are sorted lexicographically by integer index, and all per-cell outputs follow that order. Voxel Grid Query tests membership in an occupied cell, not inside a solid mesh.

The dedicated Voxel Grid socket shares the grid without copying. Nodes treat grids as read-only. Point cloud colors are averaged by Open3D; mesh voxelization does not preserve colors. See https://www.open3d.org/docs/0.19.0/tutorial/geometry/voxelization.html.
