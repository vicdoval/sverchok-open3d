Point Cloud Global Registration
===============================

Estimates an initial rigid source-to-target transform using FPFH features computed on voxel-downsampled copies of both clouds. Choose robust RANSAC or Fast Global Registration. Voxel Size controls sampling and the normal/feature neighborhoods; Distance Factor multiplies it to define the correspondence cutoff. RANSAC and FGR have independent iteration limits.

Outputs the matrix, a transformed copy of the full source, fitness, inlier RMSE and correspondence pairs referring to the original full-resolution clouds. The estimated transform can initialize ICP for refinement. Symmetric, sparse, low-overlap or repetitive clouds may produce poor results; inspect fitness and residuals. Global matching is heuristic and not guaranteed to find the correct alignment. Input geometry and normals remain unchanged.
