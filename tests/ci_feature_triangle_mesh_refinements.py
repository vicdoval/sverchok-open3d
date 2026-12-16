import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Triangle Mesh refinements CI','SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.compute_vertex_normals()
    box.vertex_colors = o3d.utility.Vector3dVector(np.linspace(0,1,24).reshape(8,3))
    box.triangle_material_ids = o3d.utility.IntVector([0]*12)
    box.textures = [o3d.geometry.Image(np.zeros((4,4,3),dtype=np.uint8))]
    v = np.asarray(box.vertices).copy()
    uv = np.asarray(box.triangle_uvs).copy()
    sharp = tree.nodes.new('SvO3TriangleMeshSharpenNode')
    sharp.scope = 'Vertex'
    mesh = sharp.process_data([[box],[1],[.1]])[0]
    assert not np.allclose(np.asarray(mesh.vertices),v)
    np.testing.assert_array_equal(np.asarray(mesh.vertex_colors),np.asarray(box.vertex_colors))
    np.testing.assert_array_equal(np.asarray(mesh.triangle_uvs),uv)
    assert mesh.has_triangle_material_ids() and len(mesh.textures)==1
    sharp.scope = 'Color'
    mesh = sharp.process_data([[box],[1],[.1]])[0]
    np.testing.assert_array_equal(np.asarray(mesh.vertices),v)
    assert not np.allclose(np.asarray(mesh.vertex_colors),np.asarray(box.vertex_colors))
    sim = tree.nodes.new('SvO3TriangleMeshSimplifyNode')
    sphere = o3d.geometry.TriangleMesh.create_sphere(resolution=10)
    original = len(sphere.triangles)
    sim.limit_error = True
    result = sim.process_data([[sphere],[100],[1],[1],[.1],[1000],[.5]])[0]
    assert 0 < len(result.triangles) < original
    sim.method = 'tensor_decimation'
    result = sim.process_data([[sphere],[100],[1],[1],[.1],[1000],[.5]])[0]
    assert 0 < len(result.triangles) < original
    same = sim.process_data([[box],[100],[1],[1],[.1],[1000],[0]])[0]
    assert same is not box and same.has_triangle_uvs()
    # Multiple radii and legacy scalar radius both work on a planar point grid.
    points = [[x,y,0] for x in range(4) for y in range(4)]
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    cloud.normals = o3d.utility.Vector3dVector([[0,0,1]]*len(points))
    node = tree.nodes.new('SvO3TriangleMeshFromPointCloudNode')
    node.method = 'BALL_PIVOTING'
    meshes,_ = node.process_data([[cloud,cloud],[1,1],[[1,2],1],[5,5],[1.1,1.1],[0,0]])
    assert all(len(m.triangles)>0 for m in meshes)
    np.testing.assert_array_equal(np.asarray(box.vertices),v)
    np.testing.assert_array_equal(np.asarray(box.triangle_uvs),uv)
    assert len(sphere.triangles)==original
finally:
    bpy.data.node_groups.remove(tree)
