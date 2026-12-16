import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from mathutils import Matrix

BOX_EDGES = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),
             (0,4),(1,5),(2,6),(3,7)]
BOX_SIGNS = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                      [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])


class SvO3TriangleMeshBoundingBoxNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Axis-aligned or oriented bounding boxes."""
    bl_idname = 'SvO3TriangleMeshBoundingBoxNode'
    bl_label = 'Triangle Mesh Bounding Box'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    mode: EnumProperty(items=[('AABB','Axis Aligned',''), ('OBB','Oriented',''),
                              ('MINIMAL','Minimal Oriented','')],
                       default='AABB', update=updateNode)
    robust: BoolProperty(name='Robust', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.outputs.new('SvVerticesSocket', 'Vertices')
        self.outputs.new('SvStringsSocket', 'Edges')
        self.outputs.new('SvVerticesSocket', 'Center')
        self.outputs.new('SvVerticesSocket', 'Size')
        self.outputs.new('SvMatrixSocket', 'Matrix')
        self.outputs.new('SvStringsSocket', 'Volume')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')
        if self.mode != 'AABB':
            layout.prop(self, 'robust')

    def process_data(self, params):
        vertices, edges, centers, sizes, matrices, volumes = [], [], [], [], [], []
        for mesh in params[0]:
            coords = np.asarray(mesh.vertices)
            if not len(coords) or not np.isfinite(coords).all():
                raise ValueError('Bounding Box requires finite nonempty vertices')
            if self.mode == 'AABB':
                box = mesh.get_axis_aligned_bounding_box()
                center, size, rotation = box.get_center(), box.get_extent(), np.eye(3)
            else:
                if not self.robust and (len(coords) < 4 or
                        np.linalg.matrix_rank(coords - coords[0]) < 3):
                    raise ValueError('Oriented boxes require noncoplanar vertices; try Robust or Axis Aligned')
                method = mesh.get_oriented_bounding_box if self.mode == 'OBB' else mesh.get_minimal_oriented_bounding_box
                box = method(robust=self.robust)
                center, size, rotation = box.center, box.extent, box.R
            transform = np.eye(4)
            transform[:3,:3] = rotation
            transform[:3,3] = center
            vertices.append(((BOX_SIGNS * size / 2) @ rotation.T + center).tolist())
            edges.append(list(BOX_EDGES))
            centers.append([center.tolist()])
            sizes.append([size.tolist()])
            matrices.append(Matrix(transform.tolist()))
            volumes.append(float(np.prod(size)))
        return vertices, edges, centers, sizes, matrices, volumes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshBoundingBoxNode,))
