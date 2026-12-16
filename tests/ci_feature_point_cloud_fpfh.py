import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_fpfh import compute_fpfh

tree = bpy.data.node_groups.new('FPFH CI','SverchCustomTreeType')
try:
    rng = np.random.default_rng(42)
    pts = rng.normal(size=(120,3))
    normals = rng.normal(size=(120,3))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    c.normals = o3d.utility.Vector3dVector(normals*2)
    normalized = o3d.geometry.PointCloud(c)
    normalized.normalize_normals()
    node = tree.nodes.new('SvO3PointCloudFPFHNode')
    node.output_numpy = True
    for mode,param in [('KNN',o3d.geometry.KDTreeSearchParamKNN(knn=15)),
                       ('HYBRID',o3d.geometry.KDTreeSearchParamHybrid(radius=1.5,max_nn=15))]:
        node.mode = mode
        out,repeat = node.process_data([[c,c],[15,15],[1.5,1.5]])
        assert out is repeat and out.shape == (120,33) and out.flags.c_contiguous
        expected = o3d.pipelines.registration.compute_fpfh_feature(normalized,param)
        np.testing.assert_allclose(out,np.asarray(expected.data).T,atol=1e-10)
        assert np.isfinite(out).all()
        assert np.any(out)
    np.testing.assert_array_equal(np.asarray(c.normals),normals*2)
    np.testing.assert_array_equal(np.asarray(c.points),pts)
    assert compute_fpfh(o3d.geometry.PointCloud(),'KNN',3,.5).shape == (0,33)
    single = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0]]))
    single.normals = o3d.utility.Vector3dVector([[0,0,1]])
    np.testing.assert_array_equal(compute_fpfh(single,'KNN',3,.5),np.zeros((1,33)))
    try:
        compute_fpfh(o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts)),'KNN',3,.5)
    except ValueError as exc:
        assert 'normals' in str(exc)
    else:
        raise AssertionError('Missing normals accepted')
finally:
    bpy.data.node_groups.remove(tree)
