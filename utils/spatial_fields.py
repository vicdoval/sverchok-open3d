"""Sverchok fields backed by reusable Open3D spatial acceleration."""
import numpy as np
from sverchok.utils.field.scalar import SvScalarField
from sverchok.utils.field.vector import SvVectorField
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.spatial_validation import finite_float32


def grid_points(xs, ys, zs):
    coords = np.broadcast_arrays(xs, ys, zs)
    return np.stack(coords, axis=-1).reshape(-1, 3), coords[0].shape


def batches(points, size):
    for start in range(0, len(points), size):
        yield slice(start, min(start + size, len(points)))


class O3DScalarField(SvScalarField):
    def __init__(self, scene, mode='DISTANCE', samples=1, batch_size=262144):
        self.scene = scene
        self.mode = mode
        self.samples = samples
        self.batch_size = batch_size
        self.__description__ = 'Open3D ' + mode

    def evaluate(self, x, y, z):
        return float(self.evaluate_grid([x], [y], [z])[0])

    def evaluate_grid(self, xs, ys, zs):
        points, shape = grid_points(xs, ys, zs)
        values = np.empty(len(points), dtype=np.float32)
        for sl in batches(points, self.batch_size):
            query = o3d.core.Tensor(finite_float32(points[sl],'Field points'))
            if self.mode == 'SIGNED':
                result = self.scene.compute_signed_distance(query, nsamples=self.samples)
            elif self.mode == 'OCCUPANCY':
                result = self.scene.compute_occupancy(query, nsamples=self.samples)
            else:
                result = self.scene.compute_distance(query)
            values[sl] = result.numpy()
        return values.reshape(shape)


class O3DClosestVectorField(SvVectorField):
    def __init__(self, scene, mode='DISPLACEMENT', batch_size=262144):
        self.scene = scene
        self.mode = mode
        self.batch_size = batch_size
        self.__description__ = 'Open3D ' + mode

    def evaluate_grid(self, xs, ys, zs):
        points, shape = grid_points(xs, ys, zs)
        values = np.empty((len(points), 3), dtype=np.float64)
        for sl in batches(points, self.batch_size):
            query = o3d.core.Tensor(finite_float32(points[sl],'Field points'))
            result = self.scene.compute_closest_points(query)
            if self.mode == 'NORMAL':
                values[sl] = result['primitive_normals'].numpy()
            elif self.mode == 'POSITION':
                values[sl] = result['points'].numpy()
            else:
                values[sl] = result['points'].numpy() - points[sl]
        return tuple(values[:, i].reshape(shape) for i in range(3))
