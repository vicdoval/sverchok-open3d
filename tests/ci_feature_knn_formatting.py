"""Numerical equivalence and isolated KNN formatting benchmark."""
from statistics import median
from time import perf_counter
import numpy as np
from sverchok_open3d.utils.point_cloud_neighbors import format_knn_batch


def reference(data, ids, d2):
    indices, distances, positions = [], [], []
    for row in range(len(ids)):
        ii = ids[row].astype(np.int64)
        dd = np.sqrt(np.maximum(d2[row], 0))
        order = np.lexsort((ii, dd))
        ii, dd = ii[order], dd[order]
        indices.append(ii)
        distances.append(dd)
        positions.append(data[ii])
    return indices, distances, positions


rng = np.random.default_rng(42)
data = rng.normal(size=(50000, 3))
for n, k in [(0, 5), (1, 1), (64, 1), (123, 8), (31, 32)]:
    ids = rng.integers(0, len(data), (n, k), dtype=np.int32)
    d2 = rng.integers(-1, 8, (n, k)).astype(np.float64)
    expected = reference(data, ids, d2)
    result = format_knn_batch(data, ids, d2)
    for a, b in zip(expected, result):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)
            assert x.dtype == y.dtype

for n, k in [(10000, 8), (100000, 8), (31250, 32)]:
    ids = rng.integers(0, len(data), (n, k), dtype=np.int32)
    d2 = rng.random((n, k))
    timings = []
    for fn in (reference, format_knn_batch):
        fn(data, ids, d2)
        samples = []
        for _ in range(3):
            start = perf_counter()
            fn(data, ids, d2)
            samples.append((perf_counter() - start) * 1000)
        timings.append(median(samples))
    print(f'KNN FORMAT {n} x {k}: old={timings[0]:.3f}ms new={timings[1]:.3f}ms speedup={timings[0]/timings[1]:.2f}x')
