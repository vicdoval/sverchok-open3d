Triangle Mesh Separate Loose
============================
Functionality
-------------

Separates a Triangle Mesh into edge-connected triangle clusters.

Input
-----

**O3D Triangle Mesh**
    Source mesh.

Parameters
----------

**Flat List**
    When enabled, all resulting meshes are flattened into one list.

    When disabled, separated parts remain grouped by source mesh.

Outputs
-------

**O3D Triangle Mesh**
    Separated connected components.

**Num of Triangles**
    Triangle count for each connected component.

**Area**
    Surface area for each connected component.

Open3D Reference
----------------

* `TriangleMesh.cluster_connected_triangles <https://www.open3d.org/docs/latest/python_api/open3d.geometry.TriangleMesh.html#open3d.geometry.TriangleMesh.cluster_connected_triangles>`_

Components are built directly from grouped triangle indices and compacted vertices, retaining point and face normals, vertex colors, triangle UVs, material IDs and the source texture table when present. Unreferenced vertices are omitted as before. Cluster and triangle order follow Open3D's cluster IDs and source triangle order. When only triangle count or area is connected, component meshes are not constructed.
