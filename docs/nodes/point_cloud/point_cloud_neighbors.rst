Point Cloud Nearest Neighbors
=============================

Finds up to K nearest source points per query, optionally restricted to a positive radius. Uses batched Open3D CPU tensor neighbor search with Float64 coordinates and Euclidean (not squared) distances. Outputs per-query lists of original point indices, distances and positions, plus neighbor counts. Empty clouds and misses produce empty rows, without padding or sentinel positions. K is capped at the source point count. Returned neighbors are sorted by distance then index; which tied points are retained at the K boundary follows the backend. Queries at source points include the point itself. The index is reused within one evaluation for the same source and search settings, and never modifies the input cloud.

Batch Size limits temporary query records, not the total number of returned neighbors. Large K or many queries can still consume substantial memory. The radius mode is bounded by K, not an unlimited radius search.
