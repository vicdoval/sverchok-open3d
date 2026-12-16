Open3D Export
=============
Functionality
-------------

Writes Open3D Point Clouds or Triangle Meshes to disk. Export is executed when
the **EXPORT** button is pressed.

Inputs
------

**Folder Path**
    Destination folder (must already exist). A trailing path separator is not
    required. Blender-relative paths are resolved before writing. If multiple
    folder paths are supplied, the first is used.

**O3D Point Cloud**
    Point Clouds to export when **Export** is set to **Point Cloud**.

**O3D Triangle Mesh**
    Triangle Meshes to export when **Export** is set to **Triangle Mesh**.

Parameters
----------

**Export**
    Selects Point Cloud or Triangle Mesh output.

**Base Name**
    Base file name, without directory components. Objects are numbered
    sequentially from 00000. Existing files of the same name may be overwritten.
    An empty name uses the geometry-specific default.

**Write ASCII**
    Writes human-readable text where supported. Disabled by default; binary
    PLY is usually smaller and faster.

**Compressed**
    Requests compressed output where supported.

**Print Progress in console**
    Displays Open3D export progress.

Triangle Mesh only:

**Write Vertex Normals**
    Include vertex normals when available.

**Write Vertex Colors**
    Include vertex colors when available.

**Write Triangle UVs**
    Include triangle UV coordinates when available.

Output Formats
--------------

The current node writes Point Clouds as ``.ply`` and Triangle Meshes as
``.obj``.

Open3D Reference
----------------

* `open3d.io.write_point_cloud <https://www.open3d.org/docs/latest/python_api/open3d.io.write_point_cloud.html>`_
* `open3d.io.write_triangle_mesh <https://www.open3d.org/docs/latest/python_api/open3d.io.write_triangle_mesh.html>`_

An export reports success only if every Open3D write succeeds. A failed
write stops the operation and reports the failing path; previously written
files are not removed. Export is manual, not triggered by graph evaluation.
