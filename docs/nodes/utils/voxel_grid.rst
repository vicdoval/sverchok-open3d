Voxel Grid
==========

Voxelize creates sparse occupied cells from triangle surfaces or point clouds. It does not fill the interior of a closed mesh. Voxel Size is a positive cell edge length in scene units. Grid origin is chosen by Open3D, so grids built independently do not necessarily align.

Voxel Grid Out exposes centers, integer cell indices, colors (RGBA), origin and voxel size. The cells are sorted lexicographically by integer index, and all per-cell outputs follow that order. Voxel Grid Query tests membership in an occupied cell, not inside a solid mesh.

The dedicated Voxel Grid socket shares the grid without copying. Nodes treat grids as read-only. Point cloud colors are averaged by Open3D; mesh voxelization does not preserve colors. See https://www.open3d.org/docs/0.19.0/tutorial/geometry/voxelization.html.

Boolean and surface extraction
------------------------------

Voxel Grid Boolean supports union, intersection, A minus B and symmetric difference. Both grids must have the same voxel size and origins offset by integer cells (within numerical tolerance). No resampling is performed. Output uses A's lattice and A's color for shared cells. Inputs are unchanged.

Voxel Grid Surface emits outward-facing quads on exposed cell faces and shares vertices at identical lattice corners. Internal faces between occupied neighbors are omitted. Edge- or corner-touching cells can produce non-manifold topology; no smoothing or greedy quad merging is performed. Colors are not emitted by this node.

Solid voxelization
------------------

Solid Voxelize selects cells whose centers lie inside a watertight triangle mesh using Open3D occupancy queries. The Origin is the lattice corner at index (0,0,0), defaulting to world origin. Use identical Origin and Voxel Size for aligned Boolean operands. The method is a center-sampled approximation; thin features smaller than a voxel may disappear, and centers exactly on a surface have ambiguous membership. It is not conservative surface voxelization. Input meshes are unchanged. Candidate centers are evaluated in blocks; Max Candidate Cells prevents unbounded work for large bounding boxes. Occupied cells are stored sparsely, but processing time depends on the full bounding box. Colors are a constant gray. Nested intersecting shells are not Boolean unions.

Voxel morphology
----------------

Voxel Grid Morphology applies dilation, erosion, opening or closing to the occupied cell set. Choose six face neighbors (Manhattan distance) or 26 face/edge/corner neighbors (Chebyshev distance). Iterations specifies the number of passes per stage; zero returns an equivalent independent grid. Opening erodes then dilates; closing dilates then erodes. Origin and cell size are preserved. Existing cells retain their original colors, while newly occupied cells are gray. Max Cells limits intermediate expansion. Compact grids can use optional SciPy ndimage binary morphology on a bounded temporary Boolean array. Sparse Python sets remain the fallback for dispersed grids, small inputs or unavailable SciPy. Both paths preserve the same cell sets, colors and intermediate Max Cells guard. Dense allocation is limited to 8 million cells and is also bounded by input density and Max Cells. Results approximate morphology at the chosen voxel resolution.

Voxel scalar field
------------------

Voxel Grid Scalar Field outputs a native Sverchok scalar field. Cell mode returns 0 or 1 according to voxel membership. Trilinear mode interpolates the binary values at cell centers, giving a continuous field in [0,1]; use an isovalue of 0.5 as a starting point for Marching Cubes. The result is not a signed distance field and interpolation can round or alter thin features. The field stores a sorted snapshot of occupied integer cell indices and performs vectorized NumPy lookups in batches without allocating a dense volume. Re-evaluating the node rebuilds its snapshot. The input grid is unchanged.

Greedy surface extraction
-------------------------

Voxel Grid Surface now offers Cell Faces (unchanged default) and Greedy. Greedy merges adjacent coplanar exposed unit faces into larger rectangular quads, preserving the geometric boundary and its orientation. It does not allocate a dense bounding box. A rectangular solid can be represented by six quads. T-junctions may occur between rectangles, so choose Cell Faces when conforming topology is required for downstream Boolean or manifold operations. Vertex and face indices differ between modes; neither mode emits colors.
