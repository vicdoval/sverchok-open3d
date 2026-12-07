Point Cloud Analysis
====================

DBSCAN assigns a cluster label to every point (-1 for noise), returns a nested list of clusters per input cloud, and a noise cloud. Radius is measured in scene units.

Segment Plane uses RANSAC to find a dominant plane ax+by+cz+d=0 and returns its coefficients, inlier indices, inlier cloud and outlier cloud. Results may vary between runs.

Distance returns the nearest target point distance for each source point. It is directional, not a symmetric cloud distance.

All operations leave input clouds unchanged.
