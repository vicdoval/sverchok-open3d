# Open3D node menu

The Add menu (Shift+A → Open 3D) groups the 92 nodes by workflow. Input, output and viewer nodes stay directly accessible under their geometry family. The submenu structure does not change node identifiers, labels, sockets or JSON examples.

## Point Cloud

Five direct input/output/viewer nodes; 24 operations in five submenus.

- **Cloud Processing** (7): downsample, outlier removal, smooth, mask, crop, join, farthest sampling.
- **Cloud Normals and Features** (5): calc normals, orient normals, local features, density, fpfh.
- **Cloud Segmentation and Geometry** (4): dbscan, segment plane, convex hull, hidden removal.
- **Cloud Spatial Queries** (3): spatial index, neighbors, distance.
- **Cloud Registration** (5): feature matching, correspondence registration, icp, global registration, evaluate registration.

## Triangle Mesh

Four direct input/output/viewer nodes; 48 operations in six submenus.

- **Mesh Creation and Conversion** (6): primitives, text, from point cloud, isosurface, sampling, convex hull.
- **Mesh Editing and Remeshing** (8): simplify, subdivide, poke, smooth, sharpen, deform as rigid, extrude, fill holes.
- **Mesh Topology and Selection** (8): mask, crop, clip plane, slice, boolean, separate, join, clean.
- **Mesh Analysis** (8): analysis, intersect, self intersect, bounding box, bounding ellipsoid, adjacency, partition, compare.
- **Mesh Spatial Queries** (8): raycasting scene, spatial query, raycast, raycast all, thickness, visibility, spatial scalar field, spatial vector field.
- **Mesh Colors UV and Textures** (10): normals, paint, uv atlas, tangent space, normal map transform, bake texture, texture in, texture out, project images, ambient occlusion.

The extra level uses family-specific names because Sverchok generates global Blender menu class names from category titles. Utilities and Voxel Grid are unchanged.
