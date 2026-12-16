import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_neighbors import search_neighbors

def cloud(points):
    return o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.asarray(points,dtype=float).reshape(-1,3)))

tree = bpy.data.node_groups.new('Neighbors CI','SverchCustomTreeType')
try:
    c = cloud([[0,0,0],[1,0,0],[3,0,0]])
    q = [[.1,0,0],[2.8,0,0],[10,0,0]]
    node = tree.nodes.new('SvO3PointCloudNeighborsNode')
    node.batch_size = 1
    ids,dist,pos,count = node.process_data([[c],[q],[2],[.5]])
    assert ids == [[[0,1],[2,1],[2,1]]] and count == [[2,2,2]]
    np.testing.assert_allclose(dist[0],[[.1,.9],[.2,1.8],[7,9]],atol=1e-12)
    node.mode = 'HYBRID'
    ids,dist,pos,count = node.process_data([[c],[q],[20],[.5]])
    assert ids == [[[0],[2],[]]] and count == [[1,1,0]]
    assert pos[0][2] == []
    node.output_numpy = True
    result = node.process_data([[c],[q],[2],[.5]])
    assert result[2][0][2].shape == (0,3)
    assert result[0][0][0].dtype.kind == 'i'
    result = node.process_data([[cloud([])],[q],[2],[.5]])
    assert all(len(x)==0 for x in result[0][0])
    result = node.process_data([[c],[[]],[2],[.5]])
    assert not len(result[3][0])
    rng = np.random.default_rng(42)
    pts = rng.normal(size=(80,3))
    queries = rng.normal(size=(15,3))
    c = cloud(pts)
    cache = {}
    for mode in ('KNN','HYBRID'):
        ids,dist,pos,count = search_neighbors(c,queries,7,.8,mode,4,cache)
        for i,p in enumerate(queries):
            d = np.linalg.norm(pts-p,axis=1)
            want = np.argsort(d)[:7]
            if mode == 'HYBRID':
                want = want[d[want]<.8]
            np.testing.assert_array_equal(ids[i],want)
            np.testing.assert_allclose(dist[i],d[want],atol=1e-12)
            np.testing.assert_array_equal(pos[i],pts[want])
    assert len(cache)==1
    np.testing.assert_array_equal(np.asarray(c.points),pts)
finally:
    bpy.data.node_groups.remove(tree)
