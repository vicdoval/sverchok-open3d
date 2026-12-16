import bpy
import numpy as np
import open3d as o3d

tree = bpy.data.node_groups.new('Triangle Mesh textures CI', 'SverchCustomTreeType')
try:
    box = o3d.geometry.TriangleMesh.create_box(create_uv_map=True)
    box.compute_vertex_normals()
    vertices = np.asarray(box.vertices).copy()
    uv = np.asarray(box.triangle_uvs).copy()
    paint = tree.nodes.new('SvO3TriangleMeshPaintNode')
    mesh = paint.process_data([[box],[(.2,.4,.6,1)]])[0]
    assert not box.has_vertex_colors()
    np.testing.assert_allclose(np.asarray(mesh.vertex_colors), np.tile([.2,.4,.6],(8,1)))
    tex = o3d.geometry.Image(np.full((4,5,3),120,dtype=np.uint8))
    node = tree.nodes.new('SvO3TriangleMeshTextureInNode')
    textured = node.process_data([[mesh],[[tex]]])[0]
    assert not mesh.textures
    np.testing.assert_array_equal(np.asarray(textured.triangle_material_ids),np.zeros(12))
    out = tree.nodes.new('SvO3TriangleMeshTextureOutNode')
    images,pixels,w,h,ch = out.process_data([[textured,mesh]])
    assert w == [[5],[]] and h == [[4],[]] and ch == [[3],[]]
    np.testing.assert_array_equal(pixels[0][0],np.asarray(tex))
    pixels[0][0][:] = 0
    assert np.asarray(textured.textures[0]).min() == 120
    bake = tree.nodes.new('SvO3TriangleMeshBakeTextureNode')
    bake.attach = True
    meshes,images,pixels = bake.process_data([[mesh],[[]],[32],[2],[0]])
    assert len(meshes[0].textures) == 1 and not mesh.textures
    assert pixels[0].shape == (32,32,3)
    assert np.any(np.all(np.isclose(pixels[0],[.2,.4,.6],atol=1e-5),axis=-1))
    bake.source = 'DATA'
    bake.domain = 'FACE'
    meshes,images,pixels = bake.process_data([[mesh],[np.full((12,1),.7)],[16],[1],[0]])
    assert np.any(np.isclose(pixels[0],.7,atol=1e-5))
    assert meshes[0] is mesh and not mesh.textures
    # Calibrated front-facing triangle in positive camera Z.
    triangle = o3d.geometry.TriangleMesh(
        o3d.utility.Vector3dVector([[-.5,-.5,2],[0,.5,2],[.5,-.5,2]]),
        o3d.utility.Vector3iVector([[0,1,2]]))
    triangle.triangle_uvs = o3d.utility.Vector2dVector([[.1,.1],[.5,.9],[.9,.1]])
    photo = o3d.geometry.Image(np.full((64,64,3),180,dtype=np.uint8))
    project = tree.nodes.new('SvO3TriangleMeshProjectImagesNode')
    projected, images = project.process_data([[triangle],[[photo]], [[(50,50,32,32)]],[[np.eye(4)]],[32]])
    assert projected[0] is triangle and not triangle.textures
    assert np.asarray(images[0]).shape == (32,32,3)
    ao = tree.nodes.new('SvO3TriangleMeshAmbientOcclusionNode')
    if hasattr(o3d.t.geometry.TriangleMesh,'compute_ambient_occlusion'):
        images,pixels = ao.process_data([[box],[16],[4],[0]])
        assert pixels[0].shape[:2] == (16,16) and pixels[0].dtype == np.uint8
    else:
        try:
            ao.process_data([[box],[16],[4],[0]])
        except RuntimeError as error:
            assert '0.20' in str(error)
        else:
            raise AssertionError('Expected version guard')
    np.testing.assert_array_equal(np.asarray(box.vertices),vertices)
    np.testing.assert_array_equal(np.asarray(box.triangle_uvs),uv)
    assert not box.textures
finally:
    bpy.data.node_groups.remove(tree)
