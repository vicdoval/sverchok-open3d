Triangle Mesh Isosurface
========================

Extracts a triangle mesh at Iso Value from a Sverchok scalar Field using
Open3D's native isosurface operation. Min and Max define inclusive world-space
sampling bounds. Samples X/Y/Z are sample counts, not cell counts. Each
axis must have at least two samples, and the total is limited to eight million.
Fields are evaluated in batches. The Float32 volume is stored in Z,Y,X order,
then the extracted vertices are scaled and translated to world coordinates.

A contour value outside or at the extrema of the sampled range returns an
empty mesh. Surfaces touching the bounds may be open. The result is a Legacy
mesh with computed normals; no arbitrary tensor attributes are exposed.

Open3D: `create_isosurfaces <https://www.open3d.org/docs/0.19.0/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.create_isosurfaces>`_.
