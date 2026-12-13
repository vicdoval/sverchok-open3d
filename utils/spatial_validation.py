"""Validate CPU Float32 inputs before invoking native spatial kernels."""
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d


def finite_float32(values, name='Coordinates'):
    with np.errstate(over='ignore',invalid='ignore'):
        result = np.asarray(values,dtype=np.float32)
    if not np.isfinite(result).all():
        raise ValueError(f'{name} must be finite Float32 values')
    return result


def ray_tensor(origins,directions):
    origins = finite_float32(origins,'Ray origins').reshape(-1,3)
    directions = finite_float32(directions,'Ray directions').reshape(-1,3)
    if len(origins)!=len(directions):
        raise ValueError('Ray origins and directions must have equal lengths')
    if np.any(~np.any(directions!=0,axis=1)):
        raise ValueError('Ray directions must be nonzero in Float32')
    return o3d.core.Tensor(np.concatenate((origins,directions),axis=1))
