Point Cloud Spatial Index
=========================

Builds a reusable CPU nearest-neighbor index on a Float64 snapshot of point positions and optional normals. Connect the Index output to Point Cloud Nearest Neighbors or Point Cloud Local Features after switching their Geometry mode to Index. Their default Cloud mode remains available. The snapshot is independent of later edits to the source cloud. A KNN index is built eagerly; a hybrid radius index is built on demand and the previous hybrid radius is discarded when it changes. Both consumers share the KNN index. Memory includes copied positions and optional normals plus Open3D index storage. Re-evaluating the builder replaces the snapshot. No cross-evaluation identity cache is used in the direct Cloud mode.
