"""Private native tangent-space helpers; output data travels separately from mesh sockets."""
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_textures import uv_tensor


def tangent_tensor(mesh):
    if not hasattr(o3d.t.geometry.TriangleMesh,'compute_tangent_space'):
        raise RuntimeError('Tangent Space requires an Open3D build with compute_tangent_space (0.20+)')
    tensor = uv_tensor(mesh)
    if mesh.has_vertex_normals():
        normals = np.asarray(mesh.vertex_normals,dtype=np.float32)
        lengths = np.linalg.norm(normals,axis=1)
        if not np.isfinite(lengths).all() or np.any(lengths == 0):
            raise ValueError('Vertex normals must be finite and nonzero')
        tensor.vertex.normals = o3d.core.Tensor(normals/lengths[:,None])
    else:
        tensor.compute_vertex_normals()
    tensor.compute_tangent_space(False)
    return tensor
