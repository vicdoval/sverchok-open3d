Triangle Mesh Spatial Fields
============================

Scalar Field exposes unsigned distance, signed distance (negative inside) and occupancy (0 or 1) using native Sverchok scalar field sockets. Signed distance and occupancy assume watertight non-intersecting surfaces. Ray Samples is rounded up to the next odd number when even.

Vector Field exposes closest surface displacement (attraction), absolute closest position, or triangle normal. These are not smoothed vertex normals. Both field types support single evaluations and batched NumPy grid evaluation, with configurable query batch size. The fields retain a reference to a read-only scene snapshot and do not rebuild it at each evaluation. Mesh mode builds the scene; Scene mode shares it with other consumers. Queries use Float32 coordinates internally.
