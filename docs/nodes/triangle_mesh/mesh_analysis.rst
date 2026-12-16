Triangle Mesh Analysis
======================

Reports surface area, enclosed volume, watertightness, edge and vertex manifoldness, orientability, self-intersection, boundary edges, non-manifold edges and Euler characteristic V-E+F. Edge manifoldness permits boundary edges; boundary edges have one incident triangle and non-manifold edges have more than two incident triangles. Euler characteristic includes isolated vertices. Volume is NaN when the mesh is not watertight or orientable; consistent triangle orientation is assumed for meaningful volume.

Expensive checks are only performed when needed by connected outputs. Input geometry is unchanged.
