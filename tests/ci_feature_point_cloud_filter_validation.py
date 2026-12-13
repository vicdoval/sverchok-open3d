import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.point_cloud.point_cloud_outlier_removal import _remove_outliers

def reject(fn):
    try:
        fn()
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid filter input accepted')

tree=bpy.data.node_groups.new('Cloud filter regression','SverchCustomTreeType')
try:
    rng=np.random.default_rng(42)
    points=np.vstack((rng.uniform(0,.1,(100,3)),[[5,5,5]]))
    cloud=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    cloud.paint_uniform_color([.1,.2,.3])
    cloud.normals=o3d.utility.Vector3dVector(np.tile([0.,0,1.],(len(points),1)))
    empty=o3d.geometry.PointCloud()
    node=tree.nodes.new('SvO3PointCloudDownSampleNode')
    bbox=[[-1,-1,-1],[6,6,6]]
    for mode in ('UNIFORM','VOXEL','VOXEL_AND_TRACE'):
        node.method=mode
        meshes,indices=node.process_data([[cloud,empty],[2,2],[.05,.05],[bbox,bbox]])
        assert len(meshes)==len(indices)==2
        assert not len(meshes[1].points) and indices[1]==[]
        assert 0<len(meshes[0].points)<len(points)
        assert meshes[0].has_colors() and meshes[0].has_normals()
        if mode=='UNIFORM':
            np.testing.assert_array_equal(np.asarray(meshes[0].points),points[::2])
        elif mode=='VOXEL_AND_TRACE':
            expected,trace,_=cloud.voxel_down_sample_and_trace(.05,np.array(bbox[0],dtype=float),np.array(bbox[1],dtype=float))
            np.testing.assert_array_equal(np.asarray(meshes[0].points),np.asarray(expected.points))
            np.testing.assert_array_equal(indices[0],trace)
            assert len(indices[0])==len(meshes[0].points)
    node.method='UNIFORM'
    for nth in (0,-1,1.5,np.nan,np.inf):
        reject(lambda:node.process_data([[cloud],[nth],[.05],[bbox]]))
    node.method='VOXEL'
    for size in (0,-1,np.nan,np.inf):
        reject(lambda:node.process_data([[cloud],[2],[size],[bbox]]))
    node.method='VOXEL_AND_TRACE'
    for bounds in ([],[[0,0,0]],[[0,0,0],[np.inf,1,1]]):
        reject(lambda:node.process_data([[cloud],[2],[.05],[bounds]]))
    for mode,v1,v2 in [('STATISTICAL',10,1.5),('RADIUS',3,.12)]:
        a,b,ids,mask=_remove_outliers(cloud,v1,v2,mode)
        assert len(a.points)+len(b.points)==len(points)
        np.testing.assert_array_equal(np.flatnonzero(mask),ids)
        np.testing.assert_array_equal(np.asarray(a.points),points[ids])
        np.testing.assert_array_equal(np.asarray(b.points),points[~np.asarray(mask)])
        assert len(a.points)>0 and not mask[-1]
        a,b,ids,mask=_remove_outliers(empty,v1,v2,mode)
        assert not len(a.points) and not len(b.points) and ids==mask==[]
        for value in (0,1.5,np.inf,np.nan):
            reject(lambda:_remove_outliers(cloud,value,v2,mode))
        for value in (0,np.nan,np.inf):
            reject(lambda:_remove_outliers(cloud,v1,value,mode))
    np.testing.assert_array_equal(np.asarray(cloud.points),points)
finally:
    bpy.data.node_groups.remove(tree)
