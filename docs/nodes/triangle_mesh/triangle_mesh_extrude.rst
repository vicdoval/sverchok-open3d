Triangle Mesh Extrude
=====================

Extrudes an open triangular surface using Open3D's CPU tensor methods.

Linear mode uses Direction / Axis multiplied by Scale (the direction is
not normalized). Rotation mode uses a normalized axis through the world
origin, Angle in degrees, Resolution steps, and total Translation along
the axis. Capping controls end caps. The source mesh is not changed.

The output is geometry only: colors, normals, UVs, textures and material
IDs are not transferred because new faces are generated. Closed input
surfaces may not produce meaningful extrusions. Rotation about an arbitrary
center can be done by translating the mesh before and after the operation.

Open3D: `extrude_linear <https://www.open3d.org/docs/0.19.0/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.extrude_linear>`_ and `extrude_rotation <https://www.open3d.org/docs/0.19.0/python_api/open3d.t.geometry.TriangleMesh.html#open3d.t.geometry.TriangleMesh.extrude_rotation>`_.
