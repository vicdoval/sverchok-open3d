Triangle Mesh Smooth
====================
Functionality
-------------

Smooths an Open3D Triangle Mesh.

Inputs
------

**O3D Triangle Mesh**
    Source mesh.

**Iterations**
    Number of smoothing iterations.

**Lambda**
    Laplacian step for Laplacian and Taubin methods (default 0.5).

**Mu**
    Second Taubin step (default -0.53).

Parameters
----------

**Method**
    **Simple**, **Laplacian**, or **Taubin**.

Output
------

**O3D Triangle Mesh**
    Smoothed mesh.

Notes
-----

Filter Scope selects all vertex data, positions, colors or normals. Lambda and Mu
are passed to Open3D; unused sockets are hidden. The input remains unchanged.
The output keeps topology, UVs, materials and textures. Face normals are recomputed
when positions are filtered and face normals already exist; vertex normals outside
the selected scope are preserved (and may need recalculation after deformation).

List Matching
-------------

The node supports Sverchok list matching. The matching mode is available in
the extended node properties or from the right-click menu. Matching is applied
to the corresponding geometry and parameter lists before the Open3D operation
is evaluated.

Open3D Reference
----------------

* `TriangleMesh.filter_smooth_simple <https://www.open3d.org/docs/latest/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.filter_smooth_simple>`_
* `TriangleMesh.filter_smooth_laplacian <https://www.open3d.org/docs/latest/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.filter_smooth_laplacian>`_
* `TriangleMesh.filter_smooth_taubin <https://www.open3d.org/docs/latest/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.filter_smooth_taubin>`_
