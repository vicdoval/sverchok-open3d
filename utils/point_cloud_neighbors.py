"""NumPy-only formatting of dense KNN batches."""
import numpy as np


def format_knn_batch(data, ids, squared_distances):
    """Return per-query arrays, sorted by distance then original point index.

    Dense KNN batches have identical row lengths. Sorting and gathering the
    whole block avoids the per-query Python loop and small allocations.
    Returned rows share the corresponding batch buffer, not the source cloud.
    """
    ids = np.asarray(ids, dtype=np.int64)
    distances = np.sqrt(np.maximum(squared_distances, 0))
    order = np.lexsort((ids, distances), axis=1)
    indices = np.take_along_axis(ids, order, axis=1)
    distances = np.take_along_axis(distances, order, axis=1)
    positions = data[indices]
    return list(indices), list(distances), list(positions)
