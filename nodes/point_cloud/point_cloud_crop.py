import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty
from mathutils import Euler
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def vector(node, name, default):
    socket = node.inputs.new('SvVerticesSocket', name)
    socket.use_prop = True
    socket.default_property = default
    socket.nesting_level = 2
    socket.pre_processing = 'ONE_ITEM'
    return socket


class SvO3PointCloudCropNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Select points inside or outside an axis-aligned or oriented bounding box."""
    bl_idname = 'SvO3PointCloudCropNode'
    bl_label = 'Point Cloud Crop'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']

    def update_sockets(self, context):
        if 'Rotation' in self.inputs:
            self.inputs['Rotation'].hide_safe = self.mode != 'OBB'
        updateNode(self, context)

    mode: EnumProperty(items=[('AABB', 'Axis Aligned', 'Axis-aligned bounding box'),
                              ('OBB', 'Oriented', 'Rotated bounding box')],
                       default='AABB', update=update_sockets)
    invert: BoolProperty(name='Invert', description='Keep points outside the box',
                         default=False, update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy', description='Return indices as NumPy arrays',
                               default=False, update=updateNode)

    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        vector(self, 'Center', (0, 0, 0))
        vector(self, 'Size', (1, 1, 1))
        vector(self, 'Rotation', (0, 0, 0)).hide_safe = True
        self.outputs.new('SvO3PointCloudSocket', 'O3D Point Cloud')
        self.outputs.new('SvStringsSocket', 'Point Indices')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')
        layout.prop(self, 'invert')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        layout.prop(self, 'output_numpy')

    def process_data(self, params):
        clouds, indices = [], []
        linked = [socket.is_linked for socket in self.outputs]
        need_cloud, need_ids = linked if any(linked) else (True, True)
        for cloud, center, size, rotation in zip(*params):
            center = np.asarray(center, dtype=np.float64).reshape(3)
            size = np.asarray(size, dtype=np.float64).reshape(3)
            if not np.isfinite(center).all() or not np.isfinite(size).all() or np.any(size <= 0):
                raise ValueError('Box center must be finite and all size components finite and positive')
            if self.mode == 'AABB':
                box = o3d.geometry.AxisAlignedBoundingBox(center-size/2, center+size/2)
            else:
                angles = np.asarray(rotation, dtype=np.float64).reshape(3)
                if not np.isfinite(angles).all():
                    raise ValueError('Rotation must be finite')
                axes = np.asarray(Euler(np.deg2rad(angles).tolist(), 'XYZ').to_matrix(), dtype=np.float64)
                box = o3d.geometry.OrientedBoundingBox(center, axes, size)
            count = len(cloud.points)
            if not np.isfinite(np.asarray(cloud.points)).all():
                raise ValueError('Point coordinates must be finite')
            if count == 0:
                clouds.append(o3d.geometry.PointCloud() if need_cloud else None)
                indices.append(np.empty(0,dtype=np.int64) if self.output_numpy else [])
                continue
            # Fast path: avoid converting point indices to Python when only the cloud is requested.
            if need_cloud and not need_ids and not self.invert:
                clouds.append(cloud.crop(box))
                indices.append(None)
                continue
            inside = box.get_point_indices_within_bounding_box(cloud.points)
            clouds.append(cloud.select_by_index(inside, invert=self.invert) if need_cloud else None)
            if need_ids:
                if self.invert:
                    mask = np.ones(count, dtype=bool)
                    mask[np.asarray(inside,dtype=np.int64)] = False
                    ids = np.flatnonzero(mask)
                else:
                    # select_by_index returns points in original point order.
                    ids = np.sort(np.asarray(inside,dtype=np.int64))
                indices.append(ids if self.output_numpy else ids.tolist())
            else:
                indices.append(None)
        return clouds, indices


register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudCropNode,))
