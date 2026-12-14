# Pittsburgh Bridge example data

Source: [Keenan's 3D Model Repository – Pittsburgh Bridge](https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/).
Original archive: https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/pittsburghbridge.zip

The original scan was acquired at CMU's Panoptic Studio. The source credits Tomas Simon, Tim Godisart and Stelian Coros. The model and associated data are dedicated under [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). The dataset and reduced PLY retain this dedication; addon code remains GPL-3.0.

The reduced asset is created by tools/prepare_bridge_data.py: select a colored point-only source from the archive, remove nonfinite samples, center and uniformly scale the bounding box to 10 scene units along its longest axis, select original points on a voxel grid (not averaged centroids), write Float32 XYZ and UInt8 RGB to a binary little-endian PLY. No normals, mesh, or original ZIP are distributed. The JSON sidecar records the exact source member, counts, transform and checksums. No network connection is required to load the bundled PLY.
