Triangle Mesh Operations
========================

Triangle Mesh Boolean: union, intersection and difference A minus B. Inputs must be watertight, consistently oriented triangle meshes. Open3D's Boolean backend can fail on coplanar, touching or disjoint surfaces; an empty output is not necessarily a proof of empty intersection.

Triangle Mesh Clip Plane: returns both half-spaces. Cut boundaries are not capped.

Triangle Mesh Fill Holes: triangulates boundaries up to an approximate maximum radius; not a general mesh repair operation.

These nodes convert legacy meshes to Open3D tensor meshes internally and return legacy meshes. Input geometry is not modified. Attribute preservation is not guaranteed by the backend.

API: https://www.open3d.org/docs/0.19.0/python_api/open3d.t.geometry.TriangleMesh.html
