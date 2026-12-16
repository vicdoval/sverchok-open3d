"""Build reusable point cloud search indices."""
import bpy
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.utils.point_cloud_index import resolve_index


class SvO3PointCloudSpatialIndexNode(bpy.types.Node,SverchCustomTreeNode,SvRecursiveNode):
    bl_idname = 'SvO3PointCloudSpatialIndexNode'
    bl_label = 'Point Cloud Spatial Index'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        self.outputs.new('SvO3PointCloudIndexSocket','O3D Point Cloud Index')

    def process_data(self,params):
        cache = {}
        result = []
        for cloud in params[0]:
            index = resolve_index(cloud,cache)
            index.search()
            result.append(index)
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudSpatialIndexNode,))
