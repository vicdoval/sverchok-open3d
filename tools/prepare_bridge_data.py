"""Prepare the CC0 Pittsburgh Bridge example from the original archive.

Build-time only: pip install numpy plyfile open3d. No runtime download.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from plyfile import PlyData, PlyElement

URL = 'https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/pittsburghbridge.zip'
TARGET = 100_000


def read_candidate(archive, member):
    suffix = Path(member).suffix.lower()
    raw = archive.read(member)
    if suffix == '.ply':
        data = PlyData.read(io.BytesIO(raw))
        if any(e.name == 'face' and e.count for e in data.elements):
            return None
        v = data['vertex'].data
        names = set(v.dtype.names)
        if not {'x', 'y', 'z'}.issubset(names):
            return None
        rgb = next((c for c in [('red','green','blue'), ('r','g','b'),
                                 ('diffuse_red','diffuse_green','diffuse_blue')]
                    if set(c).issubset(names)), None)
        if rgb is None:
            return None
        return np.column_stack([v[c] for c in ('x','y','z')]), np.column_stack([v[c] for c in rgb])
    if suffix == '.obj':
        # Only accept a genuine point-only OBJ with RGB on vertex records.
        rows = []
        for line in raw.splitlines():
            if line.startswith(b'f '):
                return None
            if line.startswith(b'v '):
                parts = line.split()
                if len(parts) != 7:
                    return None
                rows.append([float(x) for x in parts[1:]])
        a = np.asarray(rows, dtype=np.float64)
        return (a[:, :3], a[:, 3:6]) if a.ndim == 2 and len(a) else None
    if suffix in ('.pcd', '.xyzrgb', '.pts'):
        import open3d as o3d
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/('cloud'+suffix)
            file.write_bytes(raw)
            c = o3d.io.read_point_cloud(str(file))
            if not c.has_colors():
                return None
            return np.asarray(c.points).copy(), np.asarray(c.colors).copy()
    return None


def choose_cloud(archive, requested=None):
    if requested:
        members = [requested]
    else:
        members = [n for n in archive.namelist()
                   if Path(n).suffix.lower() in ('.ply','.obj','.pcd','.xyzrgb','.pts')
                   and not n.startswith('__MACOSX/')]
    candidates = []
    for member in members:
        try:
            result = read_candidate(archive, member)
        except (ValueError, KeyError, TypeError) as exc:
            print(f'Skipping {member}: {exc}')
            continue
        if result is None:
            continue
        p, c = result
        print(f'Colored point-only candidate: {member}: {len(p):,} points')
        candidates.append((member, p, c))
    if not candidates:
        raise ValueError('No colored point-only source in archive; inspect archive listing')
    if requested:
        return candidates[0]
    # The author provides raw and processed clouds. Prefer explicitly raw/original
    # names, then the largest remaining colored point-only source.
    def score(item):
        name = Path(item[0]).stem.lower()
        raw = any(k in name for k in ('raw','original','unprocessed'))
        processed = any(k in name for k in ('processed','clean','smooth','filtered','remesh'))
        return (raw, not processed, len(item[1]))
    candidates.sort(key=score, reverse=True)
    return candidates[0]


def voxel_subset(points, target):
    """Select original samples, not averaged/smoothed centroids."""
    if len(points) <= target:
        return np.arange(len(points)), 0.0
    p = points - points.min(axis=0)
    def indices(size):
        q = np.floor(p/size).astype(np.int64)
        if q.max() >= (1 << 21):
            raise ValueError('Voxel index overflow')
        keys = (q[:,0] << 42) | (q[:,1] << 21) | q[:,2]
        return np.unique(keys, return_index=True)[1]
    lo, hi = 10.0/(1<<20), 10.0
    best, size = indices(hi), hi
    for _ in range(24):
        mid = (lo+hi)/2
        ix = indices(mid)
        if len(ix) <= target:
            if len(ix) > len(best):
                best, size = ix, mid
            hi = mid
        else:
            lo = mid
    return np.sort(best), size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--member', help='Explicit archive member, if needed')
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as z:
        print('Archive members:', *z.namelist(), sep='\n')
        member, points, colors = choose_cloud(z, args.member)
    source_count = len(points)
    valid = np.isfinite(points).all(axis=1) & np.isfinite(colors).all(axis=1)
    points = np.asarray(points[valid], dtype=np.float64)
    colors = np.asarray(colors[valid])
    if len(points) < 50_000:
        raise ValueError('Source has fewer than 50,000 finite colored samples')
    if colors.min() < 0:
        raise ValueError('Invalid negative color channel')
    if colors.max() <= 1:
        colors = np.rint(colors.astype(float)*255)
    elif colors.max() > 255:
        if colors.dtype.kind not in 'ui' or colors.max() > 65535:
            raise ValueError('Unsupported color range')
        colors = np.rint(colors.astype(float)*(255/65535))
    colors = colors.astype(np.uint8)
    center = (points.min(axis=0)+points.max(axis=0))/2
    extent = float(np.ptp(points,axis=0).max())
    if not np.isfinite(extent) or extent <= 0:
        raise ValueError('Invalid source extent')
    scale = 10.0/extent
    points = (points-center)*scale
    ix, voxel = voxel_subset(points, TARGET)
    if not 50_000 <= len(ix) <= TARGET:
        raise ValueError(f'Unexpected reduced count: {len(ix)}')
    p, c = points[ix].astype(np.float32), colors[ix]
    if np.unique(c,axis=0).shape[0] < 16:
        raise ValueError('Source does not appear to contain useful RGB colors')
    vertices = np.empty(len(p),dtype=[('x','<f4'),('y','<f4'),('z','<f4'),
                      ('red','u1'),('green','u1'),('blue','u1')])
    for i,k in enumerate(('x','y','z')): vertices[k]=p[:,i]
    for i,k in enumerate(('red','green','blue')): vertices[k]=c[:,i]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    PlyData([PlyElement.describe(vertices,'vertex')],text=False,byte_order='<',
            comments=['Pittsburgh Bridge, Keenan Crane 3D Model Repository, CC0 1.0',
                      'Original samples selected by voxel grid; centered, longest extent 10']).write(args.output)
    import open3d as o3d
    cloud = o3d.io.read_point_cloud(str(args.output))
    assert len(cloud.points)==len(p) and cloud.has_colors() and not cloud.has_normals()
    np.testing.assert_array_equal(np.asarray(cloud.points),p)
    np.testing.assert_allclose(np.asarray(cloud.colors),c/255.,atol=1e-8)
    size = args.output.stat().st_size
    assert size < 1_600_000, size
    meta = dict(source_url=URL, archive_member=member, license='CC0-1.0',
                source_sha256=hashlib.sha256(args.archive.read_bytes()).hexdigest(),
                source_count=source_count, finite_count=len(points), point_count=len(p),
                source_center=center.tolist(), scale=scale, voxel_size=voxel,
                bounds=[p.min(axis=0).tolist(),p.max(axis=0).tolist()],
                output_bytes=size, output_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
    args.output.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps(meta,indent=2))


if __name__ == '__main__':
    main()
