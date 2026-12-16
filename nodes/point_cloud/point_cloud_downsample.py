
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty
from mathutils import Matrix

import sverchok
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, fullList
from sverchok.utils.sv_logging import sv_logger
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

from sverchok_open3d.dependencies import open3d as o3d

class SvO3PointCloudDownSampleNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Point Cloud Out
    Tooltip: Point Cloud Out
    """
    bl_idname = 'SvO3PointCloudDownSampleNode'
    bl_label = 'Point Cloud Downsample'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_icon = 'SV_RANDOM_NUM_GEN'
    sv_dependencies = ['open3d']

    methods = [
        ('UNIFORM', "Uniform", "Uniform", 0),
        ('VOXEL', "Voxel", "Voxel", 1),
        ('VOXEL_AND_TRACE', "Voxel and Trace", "Voxel and Trace", 2),
    ]
    def update_sockets(self, context):
        self.inputs["Every N"].hide_safe = self.method != 'UNIFORM'
        self.inputs["Voxel Size"].hide_safe = self.method == 'UNIFORM'
        self.inputs["Bounding Box"].hide_safe = self.method != 'VOXEL_AND_TRACE'
        self.outputs["Index"].hide_safe = self.method != 'VOXEL_AND_TRACE'
        updateNode(self, context)
    method: EnumProperty(
        name="Method",
        items=methods,
        default='UNIFORM',
        update=update_sockets)
    every_nth: IntProperty(
        name="Every Nth.",
        default=2,
        update=updateNode)
    voxel_size: FloatProperty(
        name="Voxel Size",
        default=0.5,
        update=updateNode)
    approximate_class: BoolProperty(
        name="Approximate_class",
        default=False,
        update=updateNode)

    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        every_n =  self.inputs.new('SvStringsSocket', "Every N")
        every_n.prop_name = 'every_nth'
        every_n.nesting_level = 1
        every_n.pre_processing = 'ONE_ITEM'
        voxel_size = self.inputs.new('SvStringsSocket', "Voxel Size")
        voxel_size.prop_name = 'voxel_size'
        voxel_size.nesting_level = 1
        voxel_size.pre_processing = 'ONE_ITEM'
        voxel_size.hide_safe = True
        bbox = self.inputs.new('SvVerticesSocket', "Bounding Box")
        bbox.nesting_level = 3
        bbox.hide_safe = True


        self.outputs.new('SvO3PointCloudSocket', 'O3D Point Cloud')
        self.outputs.new('SvStringsSocket', "Index").hide_safe = True

    def draw_buttons(self, context, layout):
        layout.prop(self, 'method')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        layout.prop(self, 'method')
        layout.prop(self, 'approximate_class')

    def rclick_menu(self, context, layout):
        layout.prop_menu_enum(self, "list_match", text="List Match")

    def process_data(self, params):

        pcd_out, index_out = [], []
        for pcd, nth, voxel_size, bbox in zip(*params):
            points = np.asarray(pcd.points)
            if not np.isfinite(points).all():
                raise ValueError('Point coordinates must be finite')
            indices = []
            if self.method == 'UNIFORM':
                if not np.isfinite(nth) or nth < 1 or nth != int(nth):
                    raise ValueError('Every N must be a positive integer')
                new_pcd = pcd.uniform_down_sample(int(nth)) if len(points) else o3d.geometry.PointCloud(pcd)
            else:
                if not np.isfinite(voxel_size) or voxel_size <= 0:
                    raise ValueError('Voxel Size must be finite and positive')
                if self.method == 'VOXEL':
                    new_pcd = pcd.voxel_down_sample(float(voxel_size)) if len(points) else o3d.geometry.PointCloud(pcd)
                else:
                    if not len(points):
                        new_pcd = o3d.geometry.PointCloud(pcd)
                    else:
                        np_bbox = np.asarray(bbox,dtype=np.float64)
                        if np_bbox.ndim != 2 or np_bbox.shape[1] != 3 or len(np_bbox) < 2 or not np.isfinite(np_bbox).all():
                            raise ValueError('Bounding Box requires at least two finite 3D points')
                        min_bound = np_bbox.min(axis=0)
                        max_bound = np_bbox.max(axis=0)
                        new_pcd, new_index, _ = pcd.voxel_down_sample_and_trace(
                            float(voxel_size),min_bound,max_bound,approximate_class=self.approximate_class)
                        indices = new_index.tolist()
            pcd_out.append(new_pcd)
            # One entry per geometry in every mode, including empty inputs.
            index_out.append(indices)

        return pcd_out, index_out



def register():
    bpy.utils.register_class(SvO3PointCloudDownSampleNode)

def unregister():
    bpy.utils.unregister_class(SvO3PointCloudDownSampleNode)
