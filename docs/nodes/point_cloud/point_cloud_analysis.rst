Point Cloud Analysis
====================

DBSCAN assigns a cluster label to every point (-1 for noise), returns a nested list of clusters per input cloud, and a noise cloud. Radius is measured in scene units.

Segment Plane
-------------

Extracts up to **Max Planes** dominant planes using RANSAC. **Threshold** is the
maximum orthogonal point-to-plane distance (scene units); **Iterations** is the
number of hypotheses evaluated per plane. **Seed** initializes a local NumPy
PCG64 generator separately for each input cloud, independent of Open3D's global
random state. Identical ordered points, parameters and numerical environment
produce the same result. Cross-platform floating-point differences remain possible.

The winner maximizes point count, then minimizes squared orthogonal error.
Exact ties retain the first sampled hypothesis. Degenerate triples are ignored.
The consensus is refined by total least squares if it improves the objective.
Plane normals are unit length, with a canonical sign. Each accepted plane's
points are removed before fitting the next. **Min Points** (default 3) sets
the minimum accepted support. Increase it to avoid tiny accidental planes.
Extraction stops at Max Planes, insufficient points or no qualifying hypothesis.
Planes are not necessarily connected surfaces; use DBSCAN on inliers if needed.

Outputs are Plane (ax+by+cz+d=0), Indices (zero-based indices in the original
cloud), Plane Inliers (attribute-preserving Open3D clouds), Outliers (one final
residual cloud per input) and Matrix (one rigid 4x4 transformation per plane).
The matrix origin is the inlier centroid projected onto the fitted plane;
local Z is the canonical plane normal, local X is the least parallel world
axis projected onto the plane, and local Y completes a right-handed frame.
This defines the Sverchok plane as its local XY plane. Accepted groups are disjoint and partition the
input together with the residual. With Max Planes = 1 (default), the original
single-plane nesting is retained: one model, index list and cloud per input;
a failed fit yields empty model/indices/cloud. With Max Planes > 1, each input
has a list of models, a list of index lists and a list of inlier clouds.
Matrix follows the same plane grouping (an empty list for a failed single fit).
Enable **Flatten** to return flat parallel lists of actual planes, index lists,
inlier clouds and matrices across all input groups, including nested inputs.
With Flatten enabled, unsuccessful fits add no placeholders. Outliers is
never flattened by this toggle; it retains one residual per matched input.
When no planes qualify, the lists are empty and the entire cloud is residual. Nonfinite coordinates and invalid
parameters are rejected.

Runtime is proportional to the number of tested hypotheses and remaining
points per extraction. Reduce Iterations or downsample very large clouds first.

Distance returns the nearest target point distance for each source point. It is directional, not a symmetric cloud distance.

All operations leave input clouds unchanged.
