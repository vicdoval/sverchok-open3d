import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from mathutils import Matrix

class SvO3TriangleMeshBoundingEllipsoidNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Minimum-volume oriented enclosing ellipsoid."""
    bl_idname = 'SvO3TriangleMeshBoundingEllipsoidNode'
    bl_label = 'Triangle Mesh Bounding Ellipsoid'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    robust: BoolProperty(name='Robust',default=False,update=updateNode)
    resolution: IntProperty(name='Resolution',default=20,min=3,max=256,update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvO3TriangleMeshSocket','Ellipsoid')
        self.outputs.new('SvVerticesSocket','Center')
        self.outputs.new('SvVerticesSocket','Radii')
        self.outputs.new('SvMatrixSocket','Matrix')
        self.outputs.new('SvStringsSocket','Volume')

    def draw_buttons(self, context, layout):
        layout.prop(self,'robust')
        layout.prop(self,'resolution')
        if o3d is not None and not hasattr(o3d.geometry.TriangleMesh,'get_oriented_bounding_ellipsoid'):
            layout.label(text='Requires native ellipsoid API',icon='ERROR')

    def process_data(self, params):
        if not hasattr(o3d.geometry.TriangleMesh,'get_oriented_bounding_ellipsoid'):
            raise RuntimeError('Bounding Ellipsoid requires an Open3D build with get_oriented_bounding_ellipsoid (0.20+)')
        meshes,centers,radii,matrices,volumes = [],[],[],[],[]
        for mesh in params[0]:
            points = np.asarray(mesh.vertices)
            if len(points)<4 or not np.isfinite(points).all():
                raise ValueError('Ellipsoid requires at least four finite vertices')
            if not self.robust and np.linalg.matrix_rank(points-points[0])<3:
                raise ValueError('Ellipsoid requires noncoplanar vertices; try Robust')
            ellipsoid = mesh.get_oriented_bounding_ellipsoid(self.robust)
            center,rotation,radius = ellipsoid.center,ellipsoid.R,ellipsoid.radii
            if (not np.isfinite(center).all() or not np.isfinite(rotation).all()
                    or not np.isfinite(radius).all() or np.any(radius<=0)):
                raise RuntimeError('Invalid native ellipsoid')
            transform = np.eye(4)
            transform[:3,:3] = rotation
            transform[:3,3] = center
            result = o3d.geometry.TriangleMesh.create_sphere(resolution=self.resolution)
            np.asarray(result.vertices)[:] = (np.asarray(result.vertices)*radius)@rotation.T+center
            result.compute_vertex_normals()
            meshes.append(result)
            centers.append([center.tolist()])
            radii.append([radius.tolist()])
            matrices.append(Matrix(transform.tolist()))
            volumes.append(float(ellipsoid.volume()))
        return meshes,centers,radii,matrices,volumes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshBoundingEllipsoidNode,))
