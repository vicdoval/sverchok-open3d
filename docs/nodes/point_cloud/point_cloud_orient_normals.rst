Point Cloud Orient Normals
==========================

Orients normals that already exist, without recalculating them. Direction flips normals to the same hemisphere as a reference vector; Viewpoint flips them towards a reference position; Consistent uses Open3D tangent-plane orientation propagation with K nearest neighbors. Direction and Viewpoint preserve magnitudes and leave exactly perpendicular normals unchanged. Consistent orientation does not guarantee outward-facing normals, especially for disconnected or degenerate clouds. It requires sufficient non-degenerate input for Open3D's triangulation. K is capped at point count minus one.

The output is a copy of the input cloud with oriented normals and a separate normals list. Points and colors are preserved. Reference is used only by Direction and Viewpoint; K only by Consistent. Calculate normals first if they are missing.
