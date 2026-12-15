"""Reproducible multi-plane extraction with original indexing and socket shapes."""
import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.plane_segmentation import extract_planes
from sverchok.core.update_system import prepare_input_data
from mathutils import Matrix

rng=np.random.default_rng(42)
# Equal support, perpendicular planes, separated to avoid intersection.
a=np.column_stack((rng.uniform(1,3,(240,2)),np.zeros(240)))
b=np.column_stack((np.full(240,5.),rng.uniform(1,3,(240,2))))
noise=rng.uniform(8,10,(20,3))
p=np.vstack((a,b,noise))
perm=rng.permutation(len(p))
p=p[perm]
colors=rng.random((len(p),3))
normals=np.tile([0.,0.,1.],(len(p),1))
cloud=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(p))
cloud.colors=o3d.utility.Vector3dVector(colors)
cloud.normals=o3d.utility.Vector3dVector(normals)
args=(cloud,1e-7,400,17,5,100)
models,ids,segments,rest=extract_planes(*args)
assert len(models)==len(ids)==len(segments)==2
assert sorted(map(len,ids))==[240,240]
assert len(rest.points)==20
assert not set(ids[0]).intersection(ids[1])
remaining=np.setdiff1d(np.arange(len(p)),np.concatenate(ids))
np.testing.assert_array_equal(np.asarray(rest.points),p[remaining])
for model,ix,c in zip(models,ids,segments):
    np.testing.assert_array_equal(np.asarray(c.points),p[ix])
    np.testing.assert_array_equal(np.asarray(c.colors),colors[ix])
    np.testing.assert_array_equal(np.asarray(c.normals),normals[ix])
    np.testing.assert_allclose(np.linalg.norm(model[:3]),1.)
    assert np.max(np.abs(p[ix]@model[:3]+model[3]))<=1e-7
    assert model[np.argmax(np.abs(model[:3]))]>=0
for seed in (2,93,0):
    np.random.seed(seed)
    o3d.utility.random.seed(seed)
    m,i,_,_=extract_planes(*args)
    assert m==models and i==ids
np.testing.assert_array_equal(np.asarray(cloud.points),p)
np.testing.assert_array_equal(np.asarray(cloud.colors),colors)
# Empty, too small, collinear, insufficient support; return all as residual.
for pts,minimum in [(np.empty((0,3)),3),(p[:2],3),(np.column_stack((np.arange(12),np.zeros((12,2)))),3),(p,241)]:
    c=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    m,i,s,r=extract_planes(c,1e-7,200,0,3,minimum)
    assert m==i==s==[] and len(r.points)==len(pts)
for bad in [(0,400,17,5,100),(np.nan,400,17,5,100),(.01,1.5,17,5,100),
            (.01,400,-1,5,100),(.01,400,17,0,100),(.01,400,17,5,2)]:
    try:
        extract_planes(cloud,*bad)
    except ValueError:
        pass
    else:
        raise AssertionError(('accepted invalid parameters',bad))
# Use actual node and socket recursion; one-plane shape stays compatible.
tree=bpy.data.node_groups.new('Multi plane CI','SverchCustomTreeType')
tree.sv_process=False
try:
    node=tree.nodes.new('SvO3PointCloudSegmentPlaneNode')
    one=node.process_data([[cloud],[1e-7],[400],[17],[1],[100]])
    assert len(one[0])==1 and len(one[0][0])==4
    assert one[1][0]==ids[0]
    assert len(one[2][0].points)==240 and len(one[3][0].points)==260
    multi=node.process_data([[cloud,cloud],[1e-7]*2,[400]*2,[17]*2,[5]*2,[100]*2])
    assert multi[0]==[models,models] and multi[1]==[ids,ids]
    empty=o3d.geometry.PointCloud()
    m,i,s,r,t=node.process_data([[empty],[.01],[10],[0],[1],[3]])
    assert m==[[]] and i==[[]] and t==[[]] and not len(s[0].points) and not len(r[0].points)
    def check_matrix(model, c, mat):
        assert isinstance(mat,Matrix)
        a=np.asarray(mat,dtype=float)
        np.testing.assert_allclose(a[:3,2],model[:3],atol=1e-6)
        np.testing.assert_allclose(a[:3,:3].T@a[:3,:3],np.eye(3),atol=1e-6)
        np.testing.assert_allclose(np.linalg.det(a[:3,:3]),1.,atol=1e-6)
        np.testing.assert_allclose(a[:3,3]@model[:3]+model[3],0.,atol=1e-6)
        center=np.asarray(c.points).mean(axis=0)
        np.testing.assert_allclose(a[:3,3],center-(center@model[:3]+model[3])*np.asarray(model[:3]),atol=1e-6)
        np.testing.assert_array_equal(a[3],[0,0,0,1])
    for mm,cc,tt in zip(multi[0],multi[2],multi[4]):
        assert len(mm)==len(cc)==len(tt)==2
        for model,c,mat in zip(mm,cc,tt):
            check_matrix(model,c,mat)
    node.flatten=True
    flat=node.process_data([[cloud,empty,cloud],[1e-7]*3,[400]*3,[17]*3,[5]*3,[100]*3])
    assert flat[0]==models+models and flat[1]==ids+ids
    assert len(flat[2])==len(flat[4])==4 and len(flat[3])==3
    assert all(isinstance(t,Matrix) for t in flat[4])
    node.flatten=False
    source=tree.nodes.new('SvO3PointCloudInNode')
    viewer=tree.nodes.new('SvO3PointCloudDrawViewerNode')
    tree.links.new(source.outputs[0],node.inputs[0])
    # Recreate an already placed node with the three original sockets.
    for name in ('Seed','Max Planes','Min Points'):
        node.inputs.remove(node.inputs[name])
    node.outputs.remove(node.outputs['Matrix'])
    node.outputs['Plane Inliers'].name='Inliers'
    link=tree.links.new(node.outputs['Inliers'],viewer.inputs[0])
    node.pre_setup()
    assert len(node.inputs)==6 and len(node.outputs)==5
    assert link.from_socket==node.outputs['Plane Inliers']
    # Connect a real Matrix socket as well as the cloud output.
    transform=tree.nodes.new('SvO3Transform')
    matrix_input=next(s for s in transform.inputs if s.bl_idname=='SvMatrixSocket')
    tree.links.new(node.outputs['Matrix'],matrix_input)
    source.outputs[0].sv_set([cloud,cloud])
    prepare_input_data([source.outputs[0]],[node.inputs[0]])
    node.threshold=1e-7
    node.iterations=400
    node.seed=17
    node.max_planes=5
    node.min_points=100
    node.process()
    out=node.outputs['Plane Inliers'].sv_get(deepcopy=False)
    assert len(out)==2 and all(len(group)==2 for group in out)
    assert [len(c.points) for group in out for c in group]==[240]*4
    mats=node.outputs['Matrix'].sv_get(deepcopy=False)
    assert len(mats)==2 and all(len(group)==2 for group in mats)
    node.flatten=True
    node.process()
    out=node.outputs['Plane Inliers'].sv_get(deepcopy=False)
    mats=node.outputs['Matrix'].sv_get(deepcopy=False)
    assert len(out)==len(mats)==4 and all(isinstance(m,Matrix) for m in mats)
    # Deeply nested input also flattens; residual grouping is independent.
    source.outputs[0].sv_set([[cloud],[cloud]])
    prepare_input_data([source.outputs[0]],[node.inputs[0]])
    node.process()
    assert len(node.outputs['Plane Inliers'].sv_get(deepcopy=False))==4
    assert len(node.outputs['Matrix'].sv_get(deepcopy=False))==4
finally:
    bpy.data.node_groups.remove(tree)
print('Deterministic RANSAC: repeatability, equal support, original indices and socket nesting passed')
