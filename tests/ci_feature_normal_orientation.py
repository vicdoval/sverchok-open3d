import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Normal orientation CI','SverchCustomTreeType')
try:
    pts = np.array([[0,0,0],[1,0,0],[0,0,2]],dtype=float)
    normals = np.array([[0,0,-2],[0,0,3],[0,0,1]],dtype=float)
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    c.normals = o3d.utility.Vector3dVector(normals)
    c.colors = o3d.utility.Vector3dVector(np.ones((3,3)))
    node = tree.nodes.new('SvO3PointCloudOrientNormalsNode')
    node.output_numpy = True
    clouds,ns = node.process_data([[c],[[0,0,1]],[3]])
    np.testing.assert_array_equal(ns[0],[[0,0,2],[0,0,3],[0,0,1]])
    node.mode = 'VIEWPOINT'
    clouds,ns = node.process_data([[c],[[0,0,1]],[3]])
    np.testing.assert_array_equal(ns[0],[[0,0,2],[0,0,3],[0,0,-1]])
    np.testing.assert_array_equal(np.asarray(clouds[0].colors),np.ones((3,3)))
    np.testing.assert_array_equal(np.asarray(c.normals),normals)
    np.testing.assert_array_equal(np.asarray(c.points),pts)
    rng = np.random.default_rng(42)
    points = rng.normal(size=(100,3))
    points /= np.linalg.norm(points,axis=1)[:,None]
    sphere = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    flipped = points.copy()
    flipped[::2] *= -1
    sphere.normals = o3d.utility.Vector3dVector(flipped)
    node.mode = 'CONSISTENT'
    clouds,ns = node.process_data([[sphere],[[0,0,1]],[12]])
    alignment = np.einsum('ij,ij->i',ns[0],points)
    assert np.all(alignment > .99) or np.all(alignment < -.99)
    np.testing.assert_array_equal(np.asarray(sphere.normals),flipped)
    empty = o3d.geometry.PointCloud()
    assert node.process_data([[empty],[[0,0,1]],[3]])[1][0].shape == (0,3)
    try:
        node.process_data([[o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))],[[0,0,1]],[3]])
    except ValueError as exc:
        assert 'normals' in str(exc)
    else:
        raise AssertionError('Missing normals accepted')
finally:
    bpy.data.node_groups.remove(tree)
