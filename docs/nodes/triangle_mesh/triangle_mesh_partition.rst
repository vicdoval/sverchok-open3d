Triangle Mesh Partition
=======================

Recursively partitions triangle centroids by PCA using Open3D. **Max Faces**
is the requested positive maximum number of faces per partition.

Outputs are grouped by source mesh: **O3D Triangle Mesh** contains compact
Legacy meshes; **Partition IDs** gives a zero-based group ID for each original
face; **Face Counts** is ordered by group ID. Empty inputs produce empty
groups. Parts need not be connected or watertight; no caps are generated.

Partition labels are computed on a private geometry-only tensor. Parts are
extracted from the original Legacy mesh, retaining vertex colors and normals,
triangle normals, UVs, material IDs and the texture table when present.
Unreferenced vertices are omitted. Source face order is retained within each
group; no mesh extraction is performed when only metadata outputs are linked.

Open3D: `pca_partition <https://www.open3d.org/docs/release/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.pca_partition>`_.
