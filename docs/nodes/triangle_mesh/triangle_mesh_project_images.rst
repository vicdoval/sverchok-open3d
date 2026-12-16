Triangle Mesh Project Images
============================

Projects calibrated RGB UInt8 photographs into a UV atlas using Open3D
project_images_to_albedo. Supply one group of images or file paths per
mesh, matching intrinsics (fx, fy, cx, cy in pixels) and world-to-camera
4x4 rigid matrices. Camera coordinates follow Open3D/OpenCV: +X right,
+Y down, +Z forward. Convert Blender camera poses before use. The images
must already be undistorted. Size is the square output resolution (1–4096).

Returns a Legacy Image and mesh. Optional Set Albedo replaces the
texture table and assigns all faces material 0 on a copy; otherwise
the mesh passes through unchanged. Geometry, normals and UVs are retained.
