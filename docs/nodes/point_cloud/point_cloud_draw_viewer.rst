Point Cloud Draw Viewer
=======================

Displays Open3D point clouds directly in the 3D viewport using GPU point primitives. Does not create Blender objects or renderable geometry. Point Size is in screen pixels. Uses source RGB colors when enabled, with a fallback color for uncolored clouds. X-Ray disables depth testing. The display follows the node and tree visibility and viewport overlays.

Max Points limits preview density (default one million); zero disables the limit. Sampling is deterministic across all clouds, and affects only the display, not source geometry. A CPU Float32 snapshot is built during node evaluation; GPU buffers are created lazily in a viewport draw context and reused until the next update. Background Blender skips drawing. GPU appearance and backend support need visual testing on the target Blender installation.

The optional Colors socket overrides the source RGB with per-point RGB or RGBA, using repeat-last matching by cloud and point. Empty groups retain the original colors. The preview samples the same color indices as positions. Alpha is stored in the GPU buffer; transparent point compositing is not guaranteed by this viewer.

Full-resolution previews use contiguous array writes instead of integer-index gathering. Finite buffers are returned without a filtering copy; invalid points or colors still use the original filtering behavior. This optimizes CPU preparation only, not GPU drawing.

Optional Normals preview displays existing nonzero finite normals as line segments, normalized to Normal Length in scene units. Points and Normals can be enabled independently. Max Normals defaults to 10,000 (0 means unlimited); normals are sampled independently of point display limits, only across clouds that contain normals. Invalid normals are skipped and the source is unchanged. Normal Color controls the uniform line color. GPU rendering requires interactive testing.
