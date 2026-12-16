Point Cloud Object In
=====================

Reads native Blender PointCloud objects, selected directly or supplied through an Objects socket, into independent Open3D point clouds. Reads positions and optional named point-domain RGB(A) and vector normal attributes via bulk foreach_get. Defaults to Color and normal_o3d, matching Point Cloud Object Viewer. An empty attribute name disables the corresponding import. Radius is returned separately because Open3D legacy PointCloud has no radius attribute; radii remain in object units, even in World mode. Matrix always returns the source world transform.

Local keeps object-space coordinates and normal magnitudes. World applies the object's matrix and inverse-transpose normal transform with normalization. Evaluated reads the dependency-graph version of native point cloud objects, not arbitrary geometry sets or mesh-to-points conversion. Source data is not changed. Blender 4.5 stores coordinates and attributes in Float32, so round trips cannot preserve greater source precision. Alpha and additional custom attributes are not carried by the legacy Open3D cloud.
