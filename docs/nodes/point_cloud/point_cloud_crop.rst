Point Cloud Crop
================

Select points inside or outside a three-dimensional bounding box using native
Open3D operations. No conversion to Sverchok vertices is required. Colors,
normals and covariance data, when present, follow their original points.
The input point cloud is not modified.

Inputs
------

**O3D Point Cloud**
    Source point cloud.

**Center**
    Box center in the same coordinate system as the point cloud.

**Size**
    Full box dimensions (X, Y, Z), not half-extents. All must be finite and
    positive. Points on the box boundary are included.

**Rotation**
    XYZ Euler angles in degrees, used only in Oriented mode.

Parameters
----------

**Mode**
    Axis Aligned or Oriented.

**Invert**
    Keep the complement of the selection. Points on the boundary are excluded
    in this mode.

**Output NumPy**
    Extended properties: return original point indices as NumPy arrays rather
    than Python lists.

Outputs
-------

**O3D Point Cloud**
    Independent selected point cloud. Empty selections return empty clouds.

**Point Indices**
    Indices of retained points in the source cloud, in original point order.
    One index list or array per matched cloud/box pair.

When only the cloud output is connected and Invert is disabled, the node
uses native crop without materializing a Python list of point indices.
When only indices are connected, no output cloud is constructed.

Example
-------

To keep the eastern half of a georeferenced cloud, let the original X
bounds be xmin and xmax. Set Center X to (xmin + 3*xmax)/4 and Size X
to (xmax - xmin)/2. Set Center Y and Z to the midpoint of their respective
bounds and Size Y and Z to their full extents (or slightly larger to cover
the boundaries). For a zero extent, use a small positive size.

Crop before voxel downsampling to avoid processing the discarded region.

List Matching
-------------

Center, Size and Rotation are matched with the source clouds using
Sverchok list matching, including multiple boxes for one cloud.

Open3D Reference
----------------

* https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.PointCloud.html
* https://www.open3d.org/docs/0.19.0/python_api/open3d.geometry.OrientedBoundingBox.html
