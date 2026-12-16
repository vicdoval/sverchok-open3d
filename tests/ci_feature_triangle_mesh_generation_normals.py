import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Triangle Mesh generation CI', 'SverchCustomTreeType')
try:
    node = tree.nodes.new('SvO3TriangleMeshTextNode')
    planar, solid, empty = node.process_data([['SV','SV',''], [0,1,0]])
    assert len(planar.triangles) and len(solid.triangles) and not len(empty.triangles)
    np.testing.assert_allclose(np.ptp(np.asarray(planar.vertices)[:,2]), 0)
    np.testing.assert_allclose(np.ptp(np.asarray(solid.vertices)[:,2]), 1)
    node = tree.nodes.new('SvO3TriangleMeshPrimitivesNode')
    for mode, count in [('TETRA',4),('OCTA',8),('ICOSA',20)]:
        node.mode = mode
        mesh = node.process_data([[1],[1],[20],[5],[1],[1],[1]])[0]
        assert len(mesh.triangles) == count and mesh.is_watertight()
    node.mode = 'MOBIUS'
    mobius = node.process_data([[1],[.3],[20],[5],[1],[1],[1]])[0]
    assert len(mobius.triangles) and not mobius.is_watertight()
    class Plane:
        def evaluate_grid(self, x, y, z):
            return x - .3
    node = tree.nodes.new('SvO3TriangleMeshIsosurfaceNode')
    mesh, empty = node.process_data([[Plane(),Plane()], [(-1,-2,-3)]*2, [(2,4,5)]*2,
                                     [15,15],[11,11],[9,9],[0,10]])
    assert len(mesh.triangles) and not len(empty.triangles)
    verts = np.asarray(mesh.vertices)
    np.testing.assert_allclose(verts[:,0], .3, atol=1e-5)
    np.testing.assert_allclose(verts[:,1:].min(axis=0), [-2,-3], atol=1e-5)
    np.testing.assert_allclose(verts[:,1:].max(axis=0), [4,5], atol=1e-5)
    box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.paint_uniform_color([.1,.2,.3])
    box.triangle_material_ids = o3d.utility.IntVector([0]*12)
    box.textures = [o3d.geometry.Image(np.zeros((4,4,3), dtype=np.uint8))]
    original = np.asarray(box.vertices).copy()
    uv = np.asarray(box.triangle_uvs).copy()
    node = tree.nodes.new('SvO3TriangleMeshNormalsNode')
    meshes, vn, fn = node.process_data([[box]])
    assert not box.has_vertex_normals() and meshes[0].has_vertex_normals()
    assert len(vn[0]) == 8 and len(fn[0]) == 12
    np.testing.assert_allclose(np.linalg.norm(vn[0], axis=1), 1)
    node = tree.nodes.new('SvO3TriangleMeshSmoothNode')
    node.method = 'laplacian'
    a, b = node.process_data([[box,box], [1,1], [.1,.8], [-.53,-.53]])
    assert not np.allclose(np.asarray(a.vertices), np.asarray(b.vertices))
    assert a.has_triangle_uvs() and a.has_triangle_material_ids() and len(a.textures)
    np.testing.assert_array_equal(np.asarray(a.triangle_uvs), uv)
    node.scope = 'Color'
    c = node.process_data([[box],[1],[.5],[-.53]])[0]
    np.testing.assert_array_equal(np.asarray(c.vertices), original)
    node.scope = 'All'
    node.method = 'taubin'
    a, b = node.process_data([[box,box], [2,2], [.5,.5], [-.1,-.8]])
    assert not np.allclose(np.asarray(a.vertices), np.asarray(b.vertices))
    np.testing.assert_array_equal(np.asarray(box.vertices), original)
finally:
    bpy.data.node_groups.remove(tree)
