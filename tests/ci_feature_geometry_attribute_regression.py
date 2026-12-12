"""Regression coverage for original geometry joins and helper functions."""
import bpy
import numpy as np
import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import calc_normals, calc_mesh_tris_areas

tree = bpy.data.node_groups.new('Geometry attribute regression CI','SverchCustomTreeType')
try:
    a = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[0,0,0],[1,0,0]]))
    a.paint_uniform_color([.2,.4,.6])
    a.normals = o3d.utility.Vector3dVector([[0,0,1]]*2)
    b = o3d.geometry.PointCloud(o3d.utility.Vector3dVector([[2,0,0]]))
    node = tree.nodes.new('SvO3PointCloudJoinNode')
    joined, = node.process_data([[a,b]])
    assert joined.has_colors() and joined.has_normals()
    np.testing.assert_allclose(np.asarray(joined.colors),[[.2,.4,.6],[.2,.4,.6],[0,0,0]])
    np.testing.assert_allclose(np.asarray(joined.normals),[[0,0,1],[0,0,1],[0,0,0]])
    assert not b.has_colors() and not b.has_normals()
    assert node.process_data([[]]) == []

    a = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    a.compute_vertex_normals()
    a.compute_triangle_normals()
    a.paint_uniform_color([.1,.3,.5])
    a.triangle_material_ids = o3d.utility.IntVector([2]*12)
    b = o3d.geometry.TriangleMesh.create_box().translate((2,0,0))
    node = tree.nodes.new('SvO3TriangleMeshJoinNode')
    joined, = node.process_data([[a,b]])
    assert len(joined.vertices)==16 and len(joined.triangles)==24
    np.testing.assert_array_equal(np.asarray(joined.triangles)[12:],np.asarray(b.triangles)+8)
    assert not len(joined.vertex_normals) and not len(joined.triangle_normals)
    assert joined.has_vertex_colors() and joined.has_triangle_uvs() and joined.has_triangle_material_ids()
    np.testing.assert_allclose(np.asarray(joined.vertex_colors)[8:],0)
    np.testing.assert_allclose(np.asarray(joined.triangle_uvs)[36:],0)
    np.testing.assert_array_equal(np.asarray(joined.triangle_material_ids),[2]*12+[0]*12)
    b.compute_vertex_normals()
    b.compute_triangle_normals()
    joined, = node.process_data([[a,b]])
    np.testing.assert_allclose(np.asarray(joined.vertex_normals),np.concatenate((a.vertex_normals,b.vertex_normals)))
    np.testing.assert_allclose(np.asarray(joined.triangle_normals),np.concatenate((a.triangle_normals,b.triangle_normals)))
    assert node.process_data([[]]) == []
    assert len(a.vertices)==len(b.vertices)==8
    # Unit right triangle has area 0.5. Degenerate triangles and isolated vertices have zero normals.
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector([[0,0,0],[1,0,0],[0,1,0],[3,3,3]]),
                                   o3d.utility.Vector3iVector([[0,1,2],[0,0,1]]))
    np.testing.assert_allclose(calc_mesh_tris_areas(mesh),[.5,0])
    faces,vertices = calc_normals(mesh)
    assert np.isfinite(vertices).all() and np.isfinite(faces).all()
    np.testing.assert_array_equal(faces,[[0,0,1],[0,0,0]])
    np.testing.assert_array_equal(vertices[3],[0,0,0])
    sampler = tree.nodes.new('SvO3TriangleMeshSamplingNode')
    sampler.method = 'UNIFORM'
    box = o3d.geometry.TriangleMesh.create_box()
    assert not box.has_triangle_normals()
    out, = sampler.process_data([[box],[32],[42]])
    assert len(out.points)==32 and out.has_normals()
    assert not box.has_triangle_normals()
finally:
    bpy.data.node_groups.remove(tree)
