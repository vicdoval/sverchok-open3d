Point Cloud Registration
========================

ICP refines an initial source-to-target matrix using nearest-neighbor correspondences within Max Distance. Point to Point requires only positions; Point to Plane additionally requires target normals. Initial Matrix defaults to identity. ICP is a local method, not a global registration algorithm. The source cloud is copied before transformation.

Evaluate Registration measures an existing transformation without changing it or the clouds. Fitness is the fraction of source points with inlier correspondences. Inlier RMSE is their root mean squared distance; zero RMSE with zero fitness does not indicate a successful alignment. Correspondences are pairs of source and target indices.

API: https://www.open3d.org/docs/0.19.0/tutorial/pipelines/icp_registration.html
