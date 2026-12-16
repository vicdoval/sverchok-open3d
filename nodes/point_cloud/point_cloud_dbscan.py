import bpy
import numpy as np
from bpy.props import FloatProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

def scalar_socket(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'

class SvO3PointCloudDBSCANNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Density-based point cloud clustering."""
    bl_idname = 'SvO3PointCloudDBSCANNode'
    bl_label = 'Point Cloud DBSCAN'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    eps: FloatProperty(name='Radius', default=0.1, min=0.000001, update=updateNode)
    min_points: IntProperty(name='Min Points', default=5, min=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        scalar_socket(self, 'Radius', 'eps')
        scalar_socket(self, 'Min Points', 'min_points')
        self.outputs.new('SvStringsSocket', 'Labels')
        self.outputs.new('SvO3PointCloudSocket', 'Clusters')
        self.outputs.new('SvO3PointCloudSocket', 'Noise')

    def process_data(self, params):
        labels_out, clusters_out, noise_out = [], [], []
        for cloud, eps, min_points in zip(*params):
            if eps <= 0 or int(min_points) < 1:
                raise ValueError('Radius and Min Points must be positive')
            labels = np.asarray(cloud.cluster_dbscan(float(eps), int(min_points))) if len(cloud.points) else np.empty(0, dtype=int)
            labels_out.append(labels.tolist())
            clusters_out.append([cloud.select_by_index(np.flatnonzero(labels == label).tolist()) for label in np.unique(labels) if label >= 0])
            noise_out.append(cloud.select_by_index(np.flatnonzero(labels == -1).tolist()))
        return labels_out, clusters_out, noise_out

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudDBSCANNode,))
