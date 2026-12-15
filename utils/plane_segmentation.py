"""Deterministic, local-RNG RANSAC and sequential plane extraction.

Open3D's global RNG and parallel RANSAC can pick different equally good
hypotheses. Evaluate a fixed sequence locally instead; keep Open3D for cloud
storage and attribute-preserving selections.
"""
import numpy as np


def integer(value, name, minimum):
    if not np.isfinite(value) or value != int(value) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')
    return int(value)


def canonical(normal, offset):
    """Fix the otherwise arbitrary sign of a plane using its largest component."""
    if normal[np.argmax(np.abs(normal))] < 0:
        return -normal, -offset
    return normal, offset


def score(points, normal, offset, threshold):
    # Explicit non-BLAS contraction: no parallel reduction over hypotheses.
    distance = np.abs(np.einsum('ij,j->i', points, normal, optimize=False) + offset)
    ids = np.flatnonzero(distance <= threshold)
    error = float(np.sum(distance[ids] ** 2))
    return (len(ids), -error), ids


def fit_plane(points, threshold, iterations, rng, min_points):
    """Return a unit-normal model and local indices, or None.

    Sample three distinct points uniformly; maximize inlier count, then
    minimize squared orthogonal error. Exact ties retain the first hypothesis.
    Refine with total least squares only if the same objective improves.
    """
    n = len(points)
    if n < min_points:
        return None
    center = points.mean(axis=0)
    p = points - center
    # Draw without replacement within each triple, without allocating a
    # permutation of the whole cloud per RANSAC iteration.
    a = rng.integers(n, size=iterations)
    b = rng.integers(n-1, size=iterations)
    b += b >= a
    lo, hi = np.minimum(a,b), np.maximum(a,b)
    c = rng.integers(n-2, size=iterations)
    c += c >= lo
    c += c >= hi
    u, v = p[b]-p[a], p[c]-p[a]
    normals = np.cross(u,v)
    lengths = np.linalg.norm(normals,axis=1)
    valid = lengths > 1e-12 * np.linalg.norm(u,axis=1) * np.linalg.norm(v,axis=1)
    best = None
    for i in np.flatnonzero(valid):
        normal = normals[i]/lengths[i]
        offset = -float(np.dot(normal,p[a[i]]))
        normal, offset = canonical(normal,offset)
        rank, ids = score(p,normal,offset,threshold)
        if rank[0] >= min_points and (best is None or rank > best[0]):
            best = rank,normal,offset,ids
    if best is None:
        return None
    # Refit the consensus set; reject rank-one fits and any refinement that
    # loses support or increases residual error at equal support.
    for _ in range(3):
        rank,normal,offset,ids = best
        selected = p[ids]
        centroid = selected.mean(axis=0)
        q = selected-centroid
        eigenvalues,eigenvectors = np.linalg.eigh(q.T@q)
        if eigenvalues[1] <= max(0.,eigenvalues[2])*1e-12:
            break
        new_normal = eigenvectors[:,0]
        new_normal,new_offset = canonical(new_normal,-float(new_normal@centroid))
        new_rank,new_ids = score(p,new_normal,new_offset,threshold)
        if new_rank <= rank:
            break
        best = new_rank,new_normal,new_offset,new_ids
        if np.array_equal(ids,new_ids):
            break
    _,normal,offset,ids = best
    model = np.r_[normal,offset-float(normal@center)]
    # Report indices consistent with the final equation in original coordinates.
    _, ids = score(points,model[:3],model[3],threshold)
    if len(ids) < min_points:
        return None
    return model,ids


def extract_planes(cloud, threshold, iterations, seed, max_planes, min_points):
    """Extract disjoint clouds with indices into the original input."""
    threshold = float(threshold)
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError('Threshold must be finite and positive')
    iterations = integer(iterations,'Iterations',1)
    seed = integer(seed,'Seed',0)
    max_planes = integer(max_planes,'Max Planes',1)
    min_points = integer(min_points,'Min Points',3)
    points = np.asarray(cloud.points)
    if not np.isfinite(points).all():
        raise ValueError('Point coordinates must be finite')
    rng = np.random.Generator(np.random.PCG64(seed))
    remaining = np.arange(len(points),dtype=np.int64)
    models, indices, inliers = [], [], []
    for _ in range(max_planes):
        if len(remaining) < min_points:
            break
        fit = fit_plane(points[remaining],threshold,iterations,rng,min_points)
        if fit is None:
            break
        model, local_ids = fit
        original_ids = remaining[local_ids].tolist()
        models.append(model.tolist())
        indices.append(original_ids)
        inliers.append(cloud.select_by_index(original_ids))
        keep = np.ones(len(remaining),dtype=bool)
        keep[local_ids] = False
        remaining = remaining[keep]
    return models,indices,inliers,cloud.select_by_index(remaining.tolist())
