import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_correspondence_registration import register_pairs

def cloud(points):
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points,dtype=float)))

tree = bpy.data.node_groups.new('Correspondence registration CI','SverchCustomTreeType')
try:
    rng = np.random.default_rng(42)
    a = rng.normal(size=(80,3))
    angle = .7
    r = np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
    translation = np.array([3.,-4.,.5])
    b = a@r.T+translation
    source,target = cloud(a),cloud(b)
    pairs = np.column_stack((np.arange(80),np.arange(80)))
    node = tree.nodes.new('SvO3PointCloudCorrespondenceRegistrationNode')
    node.method = 'LEAST_SQUARES'
    node.output_numpy = True
    out = node.process_data([[source],[target],[pairs],[1e-6]])
    np.testing.assert_allclose(np.asarray(out[0][0])[:3,:3],r,atol=1e-6)
    np.testing.assert_allclose(np.asarray(out[1][0].points),b,atol=1e-10)
    assert out[5][0]==1 and out[6][0]<1e-10
    corrupt = pairs.copy()
    corrupt[:25,1] = np.roll(corrupt[:25,1],1)
    node.method = 'RANSAC'
    node.seed = 42
    node.iterations = 200
    out = node.process_data([[source],[target],[corrupt],[1e-6]])
    np.testing.assert_allclose(np.asarray(out[1][0].points),b,atol=1e-10)
    assert len(out[2][0])==55 and out[5][0]==55/80
    np.testing.assert_array_equal(out[4][0],np.arange(80)>=25)
    np.testing.assert_array_equal(np.asarray(source.points),a)
    # A collinear sample cannot define a unique rigid rotation.
    line = cloud([[0,0,0],[1,0,0],[2,0,0]])
    for method in ('LEAST_SQUARES','RANSAC'):
        try:
            register_pairs(line,line,[[0,0],[1,1],[2,2]],method,.1,10,0)
        except ValueError:
            pass
        else:
            raise AssertionError('Degenerate correspondences accepted')
    for invalid in ([[0,0],[1,1],[80,2]],[[0,0],[0,0],[1,1]],[[0,0],[1,1],[2.5,2]]):
        try:
            register_pairs(source,target,invalid,'LEAST_SQUARES',.1,10,0)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid indices accepted')
finally:
    bpy.data.node_groups.remove(tree)
