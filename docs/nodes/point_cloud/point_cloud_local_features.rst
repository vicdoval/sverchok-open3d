Point Cloud Local Features
==========================

Computes local population covariance PCA around every point, using K nearest points from the same cloud (the query point is included). Eigenvalues are descending, a >= b >= c >= 0. Linearity = (a-b)/a; Planarity = (b-c)/a; Scattering = c/a; Surface Variation = c/(a+b+c); Roughness = sqrt(c), the RMS distance to the fitted plane in scene units. Zero-variance neighborhoods return zero descriptors. K is capped at point count; fewer than three points return zero values. Normal Valid indicates that the smallest eigenvalue is isolated; line-like and isotropic neighborhoods may have no unique normal. Invalid normals are zero. Valid normals are oriented towards existing normals when supplied, otherwise the largest absolute component is made positive; this does not guarantee consistent orientation across a surface.

Uses batched Float64 Open3D nearest-neighbor search and NumPy covariance/eigendecomposition, with bounded temporary neighbor records. Does not mutate input. K controls analysis scale, not a physical radius. These are geometric descriptors, not classification labels.
