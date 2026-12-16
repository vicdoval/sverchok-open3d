import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from mathutils import Euler
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_separate import extract_components

def vector(node, name, default):
    socket = node.inputs.new('SvVerticesSocket', name)
    socket.use_prop = True
    socket.default_property = default
    socket.nesting_level = 2
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshCropNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Select complete triangles inside a bounding box."""
    bl_idname = 'SvO3TriangleMeshCropNode'
    bl_label = 'Triangle Mesh Crop'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def update_sockets(self, context):
        if 'Rotation' in self.inputs:
            self.inputs['Rotation'].hide_safe = self.mode != 'OBB'
        updateNode(self, context)

    mode: EnumProperty(items=[('AABB','Axis Aligned',''), ('OBB','Oriented','')],
                       default='AABB', update=update_sockets)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        vector(self, 'Center', (0,0,0))
        vector(self, 'Size', (1,1,1))
        vector(self, 'Rotation', (0,0,0))
        self.inputs['Rotation'].hide_safe = True
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvStringsSocket', 'Face Indices')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')

    def process_data(self, params):
        meshes, indices = [], []
        for mesh, center, size, rotation in zip(*params):
            center = np.asarray(center, dtype=np.float64).reshape(3)
            size = np.asarray(size, dtype=np.float64).reshape(3)
            if not np.isfinite([center, size]).all() or np.any(size <= 0):
                raise ValueError('Box center must be finite and all size components positive')
            if self.mode == 'AABB':
                box = o3d.geometry.AxisAlignedBoundingBox(center-size/2, center+size/2)
            else:
                angles = np.asarray(rotation, dtype=np.float64).reshape(3)
                if not np.isfinite(angles).all():
                    raise ValueError('Rotation must be finite')
                axes = np.asarray(Euler(np.deg2rad(angles).tolist(), 'XYZ').to_matrix())
                box = o3d.geometry.OrientedBoundingBox(center, axes, size)
            vertices = np.asarray(mesh.vertices)
            if not np.isfinite(vertices).all():
                raise ValueError('Mesh vertices must be finite')
            inside = np.zeros(len(vertices), dtype=bool)
            inside[list(box.get_point_indices_within_bounding_box(mesh.vertices))] = True
            ids = np.flatnonzero(inside[np.asarray(mesh.triangles)].all(axis=1))
            # Extract only the selected source faces, not a second discarded mesh.
            parts = extract_components(mesh, np.zeros(len(ids), dtype=np.int64), [len(ids)], face_ids=ids) if len(ids) else []
            meshes.append(parts[0] if parts else o3d.geometry.TriangleMesh())
            indices.append(ids.tolist())
        return meshes, indices

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshCropNode,))
