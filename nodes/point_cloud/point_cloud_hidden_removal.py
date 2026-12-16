import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3PointCloudHiddenRemovalNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Estimate visible points from a camera location without reconstructing a mesh."""
    bl_idname = 'SvO3PointCloudHiddenRemovalNode'
    bl_label = 'Point Cloud Hidden Point Removal'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    radius: FloatProperty(name='Radius', default=100.0, min=1e-8, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        camera = self.inputs.new('SvVerticesSocket', 'Camera')
        camera.is_mandatory = True
        camera.nesting_level = 2
        camera.pre_processing = 'ONE_ITEM'
        scalar(self, 'Radius', 'radius')
        self.outputs.new('SvO3PointCloudSocket', 'Visible')
        self.outputs.new('SvStringsSocket', 'Indices')
        self.outputs.new('SvO3TriangleMeshSocket', 'Visibility Hull')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        visible, indices, hulls = [], [], []
        for cloud, camera, radius in zip(*params):
            camera = np.asarray(camera, dtype=float).reshape(3)
            if not np.isfinite(camera).all() or not np.isfinite(radius) or radius <= 0:
                raise ValueError('Camera and positive radius must be finite')
            if not len(cloud.points):
                visible.append(o3d.geometry.PointCloud())
                indices.append([])
                hulls.append(o3d.geometry.TriangleMesh())
                continue
            hull, ids = cloud.hidden_point_removal(camera, float(radius))
            visible.append(cloud.select_by_index(ids))
            indices.append(list(ids))
            hulls.append(hull)
        return visible, indices, hulls

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudHiddenRemovalNode,))
