"""Private CPU textures, without introducing a public tensor mesh type."""
import copy
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_tensor_geometry import geometry_tensor


def image_array(image):
    if not isinstance(image, o3d.geometry.Image):
        raise TypeError('Expected an Open3D Legacy Image')
    values = np.asarray(image)
    if (values.ndim not in (2, 3) or not values.size
            or (values.ndim == 3 and values.shape[2] not in (1, 3, 4))
            or values.dtype not in (np.uint8, np.uint16, np.float32)
            or not np.isfinite(values).all()):
        raise ValueError('Image must contain valid uint8, uint16 or float32 pixels')
    return values


def make_image(values):
    values = np.asarray(values)
    if values.ndim == 3 and values.shape[2] == 1:
        values = values[..., 0]
    return o3d.geometry.Image(np.ascontiguousarray(values))


def read_image(value):
    if isinstance(value, str):
        value = o3d.io.read_image(value)
    return make_image(image_array(value).copy())


def texture_size(size):
    if not np.isfinite(size) or int(size) != size or not 1 <= size <= 4096:
        raise ValueError('Texture size must be an integer from 1 to 4096')
    return int(size)


def uv_tensor(mesh):
    tensor = geometry_tensor(mesh)
    if not mesh.has_triangle_uvs():
        raise ValueError('Triangle UVs are required; use Triangle Mesh UV Atlas')
    uv = np.asarray(mesh.triangle_uvs, dtype=np.float32).reshape(-1, 3, 2)
    if not np.isfinite(uv).all() or np.any(uv < 0) or np.any(uv > 1):
        raise ValueError('Baking requires finite UVs in [0, 1]')
    tensor.triangle.texture_uvs = o3d.core.Tensor(uv)
    return tensor


def attach_albedo(mesh, image):
    """Explicitly replace all material IDs with one albedo slot."""
    result = copy.deepcopy(mesh)
    result.textures = [read_image(image)]
    result.triangle_material_ids = o3d.utility.IntVector(
        np.zeros(len(mesh.triangles), dtype=np.int32))
    return result
