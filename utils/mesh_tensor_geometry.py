"""Private geometry-only tensor conversion; never changes the public socket type."""
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d


def geometry_tensor(mesh):
    vertices = np.asarray(mesh.vertices, dtype=np.float32)
    triangles = np.asarray(mesh.triangles, dtype=np.int64)
    if not len(triangles) or not np.isfinite(vertices).all():
        raise ValueError('Operation requires a finite nonempty triangle mesh')
    if triangles.min() < 0 or triangles.max() >= len(vertices):
        raise ValueError('Triangle indices out of range')
    return o3d.t.geometry.TriangleMesh(o3d.core.Tensor(vertices), o3d.core.Tensor(triangles))
