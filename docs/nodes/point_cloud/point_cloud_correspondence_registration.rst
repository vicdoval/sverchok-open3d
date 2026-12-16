Point Cloud Correspondence Registration
=======================================

Estimates a proper rigid source-to-target transform from explicit source/target point index pairs, for example from Feature Matching. Least Squares fits every pair using a centered SVD, without reflections or scale. RANSAC samples three pairs using a seeded local generator, scores consensus by inlier count then squared error and refits the best consensus. Inlier Distance is a positive Euclidean threshold in scene units. At least three non-collinear pairs are required; invalid indices and duplicate pairs are rejected.

Returns Matrix, a transformed copy of Source, Inlier Pairs, residual distances and mask in the original correspondence order, Inlier Fraction and Inlier RMSE. The metrics refer only to supplied pairs, not all cloud points, and are not directly comparable to ICP fitness. Least Squares can have no threshold inliers (RMSE NaN). RANSAC uses a fixed maximum number of trials, with early exit for full consensus, and can be costly for large correspondence sets. It is not a guaranteed global optimum. Use ICP for optional refinement.
