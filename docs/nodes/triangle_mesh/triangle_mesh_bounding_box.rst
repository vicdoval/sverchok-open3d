Triangle Mesh Bounding Box
==========================

Computes an axis-aligned, PCA-oriented or minimal oriented bounding box
using Open3D Legacy methods. Robust enables the native perturbation
strategy for degenerate oriented inputs. Empty meshes are rejected.

Outputs: eight Vertices, twelve Edges, Center, Size (full local extents),
a rigid local-to-world Matrix (rotation and translation only), and Volume.
The input mesh is unchanged. The oriented algorithm may reject severely
degenerate point sets even in Robust mode.

Open3D: `get_minimal_oriented_bounding_box <https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.get_minimal_oriented_bounding_box>`_.
