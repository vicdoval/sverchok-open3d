"""Aligned sparse voxel set operations."""
import numpy as np
from sverchok_open3d.dependencies import open3d as o3d


def voxel_map(grid):
    return {tuple(int(i) for i in v.grid_index): np.asarray(v.color).copy()
            for v in grid.get_voxels()}


def grid_boolean(a, b, operation):
    size = float(a.voxel_size)
    if not np.isfinite(size) or size <= 0 or not np.isclose(size, b.voxel_size, rtol=1e-9, atol=0):
        raise ValueError('Voxel grids must have the same positive voxel size')
    shift = (np.asarray(b.origin) - np.asarray(a.origin)) / size
    rounded = np.rint(shift)
    if not np.isfinite(shift).all() or not np.allclose(shift, rounded, atol=1e-6, rtol=0):
        raise ValueError('Voxel grid origins must differ by whole cells')
    offset = tuple(int(i) for i in rounded)
    av = voxel_map(a)
    bv = {tuple(i+d for i,d in zip(k,offset)): v for k,v in voxel_map(b).items()}
    ka, kb = set(av), set(bv)
    keys = {'UNION': ka | kb, 'INTERSECTION': ka & kb, 'DIFFERENCE': ka-kb,
            'XOR': ka ^ kb}[operation]
    grid = o3d.geometry.VoxelGrid()
    grid.origin = np.asarray(a.origin).copy()
    grid.voxel_size = size
    for key in sorted(keys):
        if any(i < -2147483648 or i > 2147483647 for i in key):
            raise OverflowError('Voxel index exceeds Open3D int32 range')
        color = av[key] if key in av else bv[key]
        grid.add_voxel(o3d.geometry.Voxel(np.asarray(key, dtype=np.int32), color))
    return grid


# Quad vertices in outward-facing order on each of the six cell faces.
FACES = [
    ((-1,0,0), ((0,0,0),(0,0,1),(0,1,1),(0,1,0))),
    ((1,0,0), ((1,0,0),(1,1,0),(1,1,1),(1,0,1))),
    ((0,-1,0), ((0,0,0),(1,0,0),(1,0,1),(0,0,1))),
    ((0,1,0), ((0,1,0),(0,1,1),(1,1,1),(1,1,0))),
    ((0,0,-1), ((0,0,0),(0,1,0),(1,1,0),(1,0,0))),
    ((0,0,1), ((0,0,1),(1,0,1),(1,1,1),(0,1,1))),
]


def grid_surface(grid):
    cells = set(voxel_map(grid))
    vertices, faces, lookup = [], [], {}
    for cell in sorted(cells):
        for delta, corners in FACES:
            if tuple(i+d for i,d in zip(cell,delta)) in cells:
                continue
            face = []
            for corner in corners:
                key = tuple(i+d for i,d in zip(cell,corner))
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append(key)
                face.append(lookup[key])
            faces.append(face)
    verts = np.asarray(vertices, dtype=np.float64).reshape(-1,3)
    verts = np.asarray(grid.origin) + verts * grid.voxel_size
    return verts, np.asarray(faces, dtype=np.int64).reshape(-1,4)


def grid_surface_greedy(grid):
    """Merge exposed coplanar unit faces into sparse integer rectangles.

    The output can have T-junctions where differently sized rectangles meet.
    """
    from collections import defaultdict
    cells = {tuple(int(i) for i in v.grid_index) for v in grid.get_voxels()}
    planes = defaultdict(set)
    for cell in cells:
        for axis in range(3):
            u, v = (axis+1)%3, (axis+2)%3
            for sign in (-1, 1):
                neighbor = list(cell)
                neighbor[axis] += sign
                if tuple(neighbor) not in cells:
                    planes[axis, sign, cell[axis]+(sign>0)].add((cell[u],cell[v]))
    vertices, faces, lookup = [], [], {}
    for (axis, sign, level), remaining in sorted(planes.items()):
        u, v = (axis+1)%3, (axis+2)%3
        # A sorted seed list avoids repeatedly scanning for the minimum.
        for x,y in sorted(remaining):
            if (x,y) not in remaining:
                continue
            width = 1
            while (x+width,y) in remaining:
                width += 1
            height = 1
            while all((x+i,y+height) in remaining for i in range(width)):
                height += 1
            for i in range(width):
                for j in range(height):
                    remaining.remove((x+i,y+j))
            corners = [(x,y),(x+width,y),(x+width,y+height),(x,y+height)]
            if sign < 0:
                corners.reverse()
            face = []
            for a,b in corners:
                point = [0,0,0]
                point[axis], point[u], point[v] = level,a,b
                key = tuple(point)
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append(key)
                face.append(lookup[key])
            faces.append(face)
    verts = np.asarray(vertices,dtype=np.float64).reshape(-1,3)
    return np.asarray(grid.origin)+verts*grid.voxel_size, np.asarray(faces,dtype=np.int64).reshape(-1,4)
