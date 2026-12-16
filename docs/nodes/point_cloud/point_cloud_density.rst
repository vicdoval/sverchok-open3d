Point Cloud Density
===================

Estimates local sampling density from the Euclidean radius r to the Kth nearest other point. Surface uses k/(pi*r^2), Volume uses k/(4*pi*r^3/3), where k is capped at point count minus one. The source point itself is excluded by index, but other coincident points count. Outputs density, neighborhood radius, effective count and validity per source point. Zero radii, insufficient points or nonfinite estimates yield NaN density and false validity. Surface mode assumes a locally two-dimensional neighborhood; neither estimator corrects for boundaries, curvature or anisotropic sampling. Results are in inverse square or cubic scene units, not normalized scores.

Uses Float64 batched Open3D KNN; Cloud builds its own spatial index and Index reuses the Point Cloud Spatial Index socket. Input is not changed. Smaller K gives more local but noisier estimates.
