import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.nodes.triangle_mesh.mesh_spatial_query import make_scene,as_tensor
from sverchok_open3d.utils.spatial_validation import ray_tensor
from sverchok_open3d.utils.spatial_fields import O3DScalarField,O3DClosestVectorField

def rejects(fn):
    try:
        fn()
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid native input accepted')

box = o3d.geometry.TriangleMesh.create_box()
scene = make_scene(box)
for x in (np.nan,np.inf,1e100):
    rejects(lambda:as_tensor([[x,0,0]]))
    rejects(lambda:ray_tensor([[x,0,0]],[[1,0,0]]))
    rejects(lambda:ray_tensor([[0,0,0]],[[x,0,0]]))
    rejects(lambda:O3DScalarField(scene).evaluate(x,0,0))
    rejects(lambda:O3DClosestVectorField(scene).evaluate_grid([x],[0],[0]))
    bad = o3d.geometry.TriangleMesh(box)
    np.asarray(bad.vertices)[0,0]=x
    rejects(lambda:make_scene(bad))
for direction in ([0,0,0],[1e-100,0,0]):
    rejects(lambda:ray_tensor([[0,0,0]],[direction]))
bad = o3d.geometry.TriangleMesh(box)
np.asarray(bad.triangles)[0,0]=-1
rejects(lambda:make_scene(bad))
np.asarray(bad.triangles)[0,0]=len(bad.vertices)
rejects(lambda:make_scene(bad))
tree=bpy.data.node_groups.new('Spatial validation CI','SverchCustomTreeType')
try:
    for name in ('SvO3MeshRaycastNode','SvO3MeshRaycastAllNode','SvO3MeshThicknessNode'):
        node=tree.nodes.new(name)
        rejects(lambda:node.process_data([[box],[[[1e100,0,0]]],[[[1,0,0]]]]))
    node=tree.nodes.new('SvO3MeshVisibilityNode')
    rejects(lambda:node.process_data([[box],[[[1e100,0,0]]],[[[0,0,0]]]]))
    node=tree.nodes.new('SvO3MeshRaycastNode')
    node.output_numpy=True
    out=node.process_data([[box],[[[-1,.3,.3]]],[[[2,0,0]]]])
    np.testing.assert_allclose(out[2][0],[.5])
finally:
    bpy.data.node_groups.remove(tree)
