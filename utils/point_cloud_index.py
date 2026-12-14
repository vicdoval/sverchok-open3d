"""Reusable CPU neighbor index over an independent point cloud snapshot."""
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d


class PointCloudSpatialIndex:
    def __init__(self, cloud):
        self.points = np.asarray(cloud.points,dtype=np.float64).copy()
        if not np.isfinite(self.points).all():
            raise ValueError('Point cloud coordinates must be finite')
        self.normals = np.asarray(cloud.normals,dtype=np.float64).copy() if cloud.has_normals() else None
        self.points.setflags(write=False)
        if self.normals is not None:
            self.normals.setflags(write=False)
        self._indices = {}

    def search(self,mode='KNN',radius=None):
        # CPU hybrid and KNN use separate Open3D index entry points.
        # Keep at most one hybrid radius to bound persistent memory.
        key = (mode,radius if mode == 'HYBRID' else None)
        if key not in self._indices:
            if mode == 'HYBRID':
                for old in list(self._indices):
                    if old[0] == 'HYBRID':
                        del self._indices[old]
            index = None
            if len(self.points):
                index = o3d.core.nns.NearestNeighborSearch(o3d.core.Tensor(self.points))
                ok = index.hybrid_index(radius) if mode == 'HYBRID' else index.knn_index()
                if not ok:
                    raise RuntimeError('Open3D could not construct neighbor index')
            self._indices[key] = index
        return self._indices[key]


def resolve_index(cloud,cache):
    if isinstance(cloud,PointCloudSpatialIndex):
        return cloud
    key = id(cloud)
    if key not in cache:
        cache[key] = PointCloudSpatialIndex(cloud)
    return cache[key]


def update_index_input(node,context):
    from sverchok.data_structure import updateNode
    s = node.inputs.get('O3D Point Cloud') or node.inputs.get('O3D Point Cloud Index')
    if s is not None:
        kind = 'SvO3PointCloudIndexSocket' if node.geometry_mode == 'INDEX' else 'SvO3PointCloudSocket'
        if s.bl_idname != kind:
            s = s.replace_socket(kind, 'O3D Point Cloud Index' if node.geometry_mode == 'INDEX' else 'O3D Point Cloud')
            s.is_mandatory = True
    updateNode(node,context)
