"""Shared point viewer attribute matching without expanding Python lists."""
import numpy as np


def attribute_group(groups,index):
    if groups is None or not len(groups):
        return None
    return groups[min(index,len(groups)-1)]


def match_values(values,count,width=1,indices=None):
    """Repeat the last value (or color) per point, truncate extra values.

    Return None for empty input. Sample only requested indices when provided.
    """
    if values is None:
        return None
    data = np.asarray(values,dtype=np.float32)
    if not data.size:
        return None
    if width == 1:
        data = data.reshape(-1)
    else:
        if data.ndim == 1:
            data = data.reshape(1,-1)
        if data.ndim != 2 or data.shape[1] not in (3,4):
            raise ValueError('Expected RGB or RGBA colors')
    if not np.isfinite(data).all():
        raise ValueError('Point attributes must be finite')
    if indices is None:
        if len(data) == count:
            return data
        indices = np.arange(count,dtype=np.int64)
    return data[np.minimum(indices,len(data)-1)]


def rgba(values):
    if values.shape[1] == 4:
        return np.clip(values,0,1)
    result = np.ones((len(values),4),dtype=np.float32)
    result[:,:3] = np.clip(values,0,1)
    return result
