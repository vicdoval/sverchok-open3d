import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_textures import (
    image_array, read_image, make_image, uv_tensor, attach_albedo, texture_size)

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshProjectImagesNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Project calibrated RGB photos onto a UV atlas."""
    bl_idname = 'SvO3TriangleMeshProjectImagesNode'
    bl_label = 'Triangle Mesh Project Images'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    size: IntProperty(name='Size', default=1024, min=1, max=4096, update=updateNode)
    attach: BoolProperty(name='Set Albedo', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for typ, name, nesting in [('SvStringsSocket','Images / Paths',2),
                                    ('SvStringsSocket','Intrinsics (fx, fy, cx, cy)',3),
                                    ('SvMatrixSocket','World to Camera',2)]:
            socket = self.inputs.new(typ, name)
            socket.nesting_level = nesting
            socket.is_mandatory = True
        scalar(self, 'Size', 'size')
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvStringsSocket', 'Image')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'attach')

    def process_data(self, params):
        meshes, images_out = [], []
        for mesh, images, intrinsics, extrinsics, size in zip(*params):
            size = texture_size(size)
            if not len(images) or not len(images) == len(intrinsics) == len(extrinsics):
                raise ValueError('Provide one intrinsic and extrinsic for each image')
            tensor = uv_tensor(mesh)
            photos, ks, es = [], [], []
            for image, k, e in zip(images,intrinsics,extrinsics):
                array = image_array(read_image(image))
                if array.dtype != np.uint8 or array.ndim != 3 or array.shape[2] != 3:
                    raise ValueError('Project Images requires RGB uint8 photos')
                fx,fy,cx,cy = np.asarray(k,dtype=np.float64).reshape(4)
                e = np.asarray(e,dtype=np.float64)
                if (not np.isfinite([fx,fy,cx,cy]).all() or fx <= 0 or fy <= 0
                        or e.shape != (4,4) or not np.isfinite(e).all()
                        or not np.allclose(e[3],[0,0,0,1])
                        or not np.allclose(e[:3,:3].T @ e[:3,:3],np.eye(3),atol=1e-5)
                        or not np.isclose(np.linalg.det(e[:3,:3]),1,atol=1e-5)):
                    raise ValueError('Invalid pinhole intrinsics or rigid world-to-camera matrix')
                photos.append(o3d.t.geometry.Image(o3d.core.Tensor(array)))
                ks.append(o3d.core.Tensor([[fx,0,cx],[0,fy,cy],[0,0,1]],dtype=o3d.core.Dtype.Float64))
                es.append(o3d.core.Tensor(e,dtype=o3d.core.Dtype.Float64))
            image = tensor.project_images_to_albedo(photos,ks,es,size,False).to_legacy()
            images_out.append(image)
            meshes.append(attach_albedo(mesh,image) if self.attach else mesh)
        return meshes, images_out

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshProjectImagesNode,))
