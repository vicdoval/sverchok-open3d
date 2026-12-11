import bpy
import numpy as np
from sverchok_open3d.nodes.point_cloud.point_cloud_feature_matching import match_features

tree = bpy.data.node_groups.new('Feature matching CI','SverchCustomTreeType')
try:
    rng = np.random.default_rng(42)
    a = rng.normal(size=(80,33))
    permutation = rng.permutation(len(a))
    b = a[permutation]+rng.normal(scale=.001,size=a.shape)
    node = tree.nodes.new('SvO3PointCloudFeatureMatchingNode')
    node.output_numpy = True
    pairs,dist = node.process_data([[a],[b]])
    np.testing.assert_array_equal(pairs[0][:,0],np.arange(len(a)))
    np.testing.assert_array_equal(pairs[0][:,1],np.argsort(permutation))
    np.testing.assert_allclose(dist[0],np.linalg.norm(a-b[np.argsort(permutation)],axis=1),atol=1e-12)
    p,d = match_features([[0],[.1],[9]],[[0],[10]],False)
    np.testing.assert_array_equal(p,[[0,0],[1,0],[2,1]])
    p,d = match_features([[0],[.1],[9]],[[0],[10]],True)
    np.testing.assert_array_equal(p,[[0,0],[2,1]])
    p,d = match_features([[0],[5],[10]],[[0],[10]],False,.8)
    np.testing.assert_array_equal(p,[[0,0],[2,1]])
    p,d = match_features([[0],[.1],[9]],[[0],[10]],False,1,.2)
    np.testing.assert_array_equal(p,[[0,0],[1,0]])
    assert match_features([[0]],[[0],[0]],False,.8)[0].shape == (0,2)
    assert match_features([],b)[0].shape == (0,2)
    assert match_features(a,b[:1],False,.8)[0].shape == (0,2)
    try:
        match_features(a,b[:,:3])
    except ValueError:
        pass
    else:
        raise AssertionError('Mismatched dimensions accepted')
finally:
    bpy.data.node_groups.remove(tree)
