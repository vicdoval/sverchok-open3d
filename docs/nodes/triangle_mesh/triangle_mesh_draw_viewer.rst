Triangle Mesh Draw Viewer
=========================

Preview Open3D TriangleMesh data directly in the viewport without creating objects. Faces and wire edges can be enabled independently; edges are deduplicated triangle edges, including internal triangulation diagonals. Use Mesh Colors to interpolate existing vertex RGB, or set a uniform face color. Edges have their own uniform color. X-Ray disables depth testing. Faces use unlit vertex colors; materials, textures, lighting and transparency compositing are not implemented.

Indexed Float32 GPU buffers are created lazily in an interactive viewport. Max Triangles defaults to one million; zero disables the limit. The limit samples triangle indices across the input meshes and compacts sampled vertices, so it is a preview budget rather than geometric simplification and can produce gaps. Full resolution preserves original indexing. Source geometry is unchanged. The CPU preparation is tested headlessly; GPU appearance and depth interaction require interactive review.
