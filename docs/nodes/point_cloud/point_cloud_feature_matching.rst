Point Cloud Feature Matching
============================

Matches rows of two point-major descriptor arrays, such as FPFH, using Open3D nearest-neighbor search in feature space. Returns source/target row index pairs and Euclidean descriptor distances, ordered by source index. Mutual requires both directions to select each other. Ratio below 1 applies a strict nearest/second-nearest distance ratio on the source-to-target direction; it rejects ambiguous ties and requires at least two target rows. Ratio 1 disables this filter. Max Distance 0 disables the optional absolute distance limit.

Inputs must have the same descriptor width and finite values. Ties at the nearest-neighbor boundary follow Open3D's selection. Features are not automatically normalized. These correspondences are candidates, not a robust geometric registration; validate them using geometry before estimating transforms. Empty input returns empty arrays or lists. This implementation uses a single batch per search direction, so very large descriptor arrays require substantial memory.
