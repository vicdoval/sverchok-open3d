Triangle Mesh Draw Viewer
=========================

Preview Open3D TriangleMesh geometry using the same round points, screen-space edge quads and face shaders as Sverchok Viewer Draw+. Vertices, edges and faces are independent. Point Size and Edge Width are pixels. Flat, Shaded (facet lighting), Smooth and Normals modes use the corresponding Viewer Draw+ shaders. Smooth uses existing vertex normals when available, otherwise computes normals on the preview geometry. Edges include triangulation diagonals. X-Ray disables depth testing.

Vertex, Edge and Face Color sockets support per-mesh or per-element colors; linked groups repeat the last available value. Vertex colors may come from the source mesh or seeded random colors. Edges and faces can interpolate vertex colors. Per-edge colors follow the sorted undirected source edge order. Sampling preserves source element IDs.

Max Triangles, Max Vertices and Max Edges limit preview geometry independently (zero means unlimited). The triangle budget samples and compacts triangles, not geometric simplification. Thick edges and round points expand into quads, increasing memory relative to the old line/point primitives. GPU appearance and platform-specific rendering still require interactive validation.

Bake creates independent Blender mesh objects from the complete source geometry, including source attributes, not the sampled display or its temporary color overrides. Smooth mode enables smooth shading on the baked mesh. Deleting the viewer does not remove baked objects.

The toolbar contains three separate icon groups: Active, the four shading modes, and X-Ray. Vertex, edge and face visibility is controlled on the corresponding color socket rows, without duplicated buttons.
