import bpy
import numpy as np
import open3d as o3d

tree=bpy.data.node_groups.new('Reconstruction regression','SverchCustomTreeType')
try:
    node=tree.nodes.new('SvO3TriangleMeshFromPointCloudNode')
    node.n_threads=2
    rng=np.random.default_rng(42)
    xyz=rng.normal(size=(500,3))
    xyz/=np.linalg.norm(xyz,axis=1,keepdims=True)
    cloud=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(xyz))
    cloud.normals=o3d.utility.Vector3dVector(xyz)
    def run(c,alpha=.5,radius=.25,depth=5,scale=1.1,threshold=0):
        meshes,values=node.process_data([[c],[alpha],[radius],[depth],[scale],[threshold]])
        return meshes[0],values[0]
    node.method='POISSON'
    mesh,density=run(cloud)
    assert len(mesh.vertices)==len(density)>0
    threshold=float(np.median(density))
    filtered,values=run(cloud,threshold=threshold)
    assert 0<len(values)<len(density)
    assert len(filtered.vertices)==len(values)
    assert np.min(values)>=threshold
    node.method='BALL_PIVOTING'
    bare=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(xyz))
    mesh,values=run(bare)
    assert not bare.has_normals()
    assert len(mesh.vertices)==len(xyz)
    np.testing.assert_array_equal(np.asarray(bare.points),xyz)
    node.method='ALPHA'
    mesh,values=run(cloud,alpha=2)
    assert len(mesh.triangles)>0
    for mode in ('ALPHA','BALL_PIVOTING','POISSON'):
        node.method=mode
        mesh,values=run(o3d.geometry.PointCloud())
        assert not len(mesh.vertices) and not len(values)
    for mode,kwargs in [('ALPHA',dict(alpha=0)),('BALL_PIVOTING',dict(radius=-1)),('POISSON',dict(depth=2.5))]:
        node.method=mode
        try:
            run(cloud,**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid reconstruction parameters accepted')
finally:
    bpy.data.node_groups.remove(tree)
