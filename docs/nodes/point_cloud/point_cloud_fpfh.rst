Point Cloud FPFH
================

Computes a 33-component Fast Point Feature Histogram for each input point, using Open3D legacy registration features. K Nearest uses K neighbors; Radius + K limits the neighborhood to a physical radius and at most K points. K is capped at source point count. Normals are required and normalized on an independent copy if necessary. Orient normals consistently before computing descriptors. Empty input returns an empty (0,33) array in NumPy mode; a single point with a normal returns zeros. Degenerate or sparse neighborhoods can produce uninformative descriptors.

Features are point-major (N,33) in NumPy mode, or one list of 33 numbers per point. These descriptors are useful for registration, feature matching and geometric classification, but are not semantic labels. The underlying legacy FPFH call builds its own spatial search; it does not yet reuse the tensor Spatial Index socket. The source cloud is unchanged.
