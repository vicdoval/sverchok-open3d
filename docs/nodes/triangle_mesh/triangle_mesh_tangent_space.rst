Triangle Mesh Tangent Space
===========================

Uses native MikkTSpace tangent calculation on a private UV-mapped tensor
mesh. Requires an Open3D build with compute_tangent_space (0.20 or newer).
Normals are taken from the input or computed if absent. Outputs one
tangent, bitangent, normal and handedness sign per original vertex.
The bitangent is sign times the cross product of normal and tangent.

Outputs can be NumPy or lists. UV seams that require different tangent
frames at a shared vertex may require splitting that vertex in advance.
The node rejects unexpected changes to vertex mapping. The input
Legacy mesh and its attributes remain unchanged.
