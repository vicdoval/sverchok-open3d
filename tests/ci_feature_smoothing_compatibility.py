"""Run all native smoothing methods when available; verify version errors otherwise."""
import bpy
import numpy as np
import open3d as o3d
from sverchok.core.update_system import prepare_input_data

tree = bpy.data.node_groups.new('Smoothing compatibility CI','SverchCustomTreeType')
try:
    rng = np.random.default_rng(42)
    x,y = np.meshgrid(np.linspace(-1,1,16),np.linspace(-1,1,16))
    points = np.column_stack((x.ravel(),y.ravel(),rng.normal(0,.02,x.size)))
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    cloud.paint_uniform_color([.2,.4,.6])
    source = tree.nodes.new('SvO3PointCloudInNode')
    node = tree.nodes.new('SvO3PointCloudSmoothNode')
    sink = tree.nodes.new('SvO3PointCloudOutNode')
    tree.links.new(source.outputs[0],node.inputs[0])
    tree.links.new(node.outputs[0],sink.inputs[0])
    node.radius = .4
    node.max_neighbors = 24
    node.sigma_spatial = .2
    node.sigma_range = .1
    node.knn = 12
    node.iterations = 2
    for mode,method in [('MLS','smooth_mls'),('BILATERAL','smooth_bilateral'),
                        ('LAPLACIAN','smooth_laplacian'),('TAUBIN','smooth_taubin')]:
        node.method = mode
        for fixed in ((False,True) if mode in ('LAPLACIAN','TAUBIN') else (False,)):
            node.fixed_neighborhoods = fixed
            source.outputs[0].sv_set([cloud])
            prepare_input_data([source.outputs[0]],[node.inputs[0]])
            if not hasattr(cloud,method):
                try:
                    node.process()
                except RuntimeError as exc:
                    assert 'Open3D 0.20' in str(exc)
                else:
                    raise AssertionError('Unavailable smoothing backend not reported')
                continue
            node.process()
            result, = node.outputs[0].sv_get(deepcopy=False)
            assert result is not cloud and len(result.points)==len(points)
            assert np.isfinite(np.asarray(result.points)).all()
            assert result.has_colors()
            np.testing.assert_array_equal(np.asarray(cloud.points),points)
            assert not np.array_equal(np.asarray(result.points),points)
            print(f'SMOOTH {o3d.__version__} {mode} fixed={fixed}: OK')
finally:
    bpy.data.node_groups.remove(tree)
