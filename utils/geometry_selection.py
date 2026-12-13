"""Shared, validated geometry selection masks."""
import numpy as np


def selection_indices(values, length):
    """Integer indices; negative indices follow Python indexing."""
    a = np.asarray(values)
    if a.ndim != 1:
        raise ValueError('Indices must be a one-dimensional sequence')
    if not a.size:
        return np.empty(0,dtype=np.int64)
    if a.dtype.kind not in 'iuf' or not np.isfinite(a).all() or np.any(a != np.floor(a)):
        raise ValueError('Indices must be finite integers')
    if np.any(a < -length) or np.any(a >= length):
        raise IndexError('Geometry selection index out of bounds')
    a = a.astype(np.int64)
    a[a<0] += length
    return a


def selection_mask(values, length):
    """Boolean/0-1 mask, repeat last or truncate; empty selects nothing."""
    a = np.asarray(values)
    if a.ndim != 1:
        raise ValueError('Mask must be a one-dimensional sequence')
    if not a.size:
        return np.zeros(length,dtype=bool)
    if a.dtype.kind not in 'biuf' or not np.isfinite(a).all():
        raise ValueError('Mask must contain finite numeric or boolean values')
    a = a.astype(bool)
    if len(a) >= length:
        return a[:length]
    result = np.empty(length,dtype=bool)
    result[:len(a)] = a
    result[len(a):] = a[-1]
    return result
