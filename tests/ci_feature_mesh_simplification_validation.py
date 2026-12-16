import bpy
import numpy as np
import open3d as o3d

def reject(fn):
    try:
        fn()
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid parameter accepted')

tree=bpy.data.node_groups.new('Mesh simplification regression','SverchCustomTreeType')
try:
    mesh=o3d.geometry.TriangleMesh.create_sphere(resolution=10)
    mesh.compute_vertex_normals()
    mesh.paint_uniform_color([.2,.3,.4])
    snapshot={k:np.asarray(getattr(mesh,k)).copy() for k in ('vertices','triangles','vertex_normals','vertex_colors')}
    node=tree.nodes.new('SvO3TriangleMeshSimplifyNode')
    for mode in ('quadric_decimation','vertex_clustering','merge_by_distance'):
        node.method=mode
        out,=node.process_data([[mesh],[100],[1.],[.2],[.001]])
        assert out is not mesh and len(out.triangles)>0
        assert np.isfinite(np.asarray(out.vertices)).all()
        for attr,values in snapshot.items():
            np.testing.assert_array_equal(np.asarray(getattr(mesh,attr)),values)
        empty,=node.process_data([[o3d.geometry.TriangleMesh()],[100],[1.],[.2],[.001]])
        assert not len(empty.triangles)
    node.method='quadric_decimation'
    for target,weight in [(0,1),(1.5,1),(100,-1),(100,np.inf)]:
        reject(lambda:node.process_data([[mesh],[target],[weight],[.2],[.001]]))
    node.method='vertex_clustering'
    reject(lambda:node.process_data([[mesh],[100],[1.],[0.],[.001]]))
    node.method='merge_by_distance'
    reject(lambda:node.process_data([[mesh],[100],[1.],[.2],[np.nan]]))
    node=tree.nodes.new('SvO3TriangleMeshSubdivideNode')
    for mode in ('loop','midpoint'):
        node.method=mode
        out,=node.process_data([[mesh],[1]])
        assert len(out.triangles)==4*len(mesh.triangles)
        out,=node.process_data([[mesh],[0]])
        assert out is not mesh
        np.testing.assert_array_equal(np.asarray(out.vertices),snapshot['vertices'])
        reject(lambda:node.process_data([[mesh],[-1]]))
        reject(lambda:node.process_data([[mesh],[1.5]]))
        for attr,values in snapshot.items():
            np.testing.assert_array_equal(np.asarray(getattr(mesh,attr)),values)
finally:
    bpy.data.node_groups.remove(tree)
