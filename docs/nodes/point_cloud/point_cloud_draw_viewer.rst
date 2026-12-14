Point Cloud Draw Viewer
=======================

Displays Open3D point clouds without creating live Blender objects, using the round-point shaders and screen-space normal lines of Sverchok Viewer Draw+. Points and normals can be shown independently, with pixel sizes and widths. The point color socket accepts per-point or per-cloud colors; source RGB and deterministic random colors are also available. The toolbar groups Active separately from Points/Normals; the preview uses normal depth testing.

Max Points (one million by default) and Max Normals (10,000) are independent deterministic preview budgets. Zero disables a limit. Source indices are retained for color matching; invalid points or normals are skipped. Existing normals are normalized to Normal Length in scene units. Round point quads need more memory than native point primitives, so reduce budgets on large clouds if necessary.

Bake creates independent native Blender PointCloud objects with all source points, chosen point colors and Bake Radius in scene units. The viewport budget and pixel size do not affect baked geometry. The source remains unchanged. GPU rendering requires interactive testing.
