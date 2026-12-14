
import os
import glob
import bpy
from bpy.types import NodeSocket
from sverchok.core.sockets import SvSocketCommon
from sverchok.data_structure import (
    enum_item_4,
    get_other_socket, replace_socket,
    SIMPLE_DATA_TYPES,
    flatten_data, graft_data, map_at_level, wrap_data, unwrap_data)
from sverchok_open3d.dependencies import open3d as o3d
if o3d is not None:
    TriangleMesh = o3d.geometry.TriangleMesh
    PointCloud = o3d.geometry.PointCloud
else:
    TriangleMesh = None
    PointCloud = None
class SvO3PointCloudSocket(NodeSocket, SvSocketCommon):
    '''For Opend 3d Point Cloud data'''
    bl_idname = "SvO3PointCloudSocket"
    bl_label = "Opend3d Point Cloud Socket"
    nesting_level: bpy.props.IntProperty(default=1)
    color = (0.9583199126725049, 0.8853214990457389, 0.5110029362033784, 1.0)
    def draw(self, context, layout, node, text):
        # Keep internal socket identifiers stable for saved trees and JSON links.
        aliases = ["Point Cloud","Cloud"]
        shown = self.label or text
        if shown in aliases:
            shown = "O3D Point Cloud"
        # SvSocketCommon prefers self.label over text. Set the display label
        # only for short legacy labels; named A/B/Source/Target remain distinct.
        if self.label and self.label in aliases:
            self.label = shown
        SvSocketCommon.draw(self, context, layout, node, shown)

    def do_flatten(self, data):
        return flatten_data(data, 1, data_types=(PointCloud,))

    def do_graft(self, data):
        return graft_data(data, item_level=0, data_types=(PointCloud,))

class SvO3TriangleMeshSocket(NodeSocket, SvSocketCommon):
    '''For Opend 3d Triangle Mesh data'''
    bl_idname = "SvO3TriangleMeshSocket"
    bl_label = "Opend3d Triangle Mesh Socket"
    nesting_level: bpy.props.IntProperty(default=1)
    color = (0.7932965189126601, 0.6152367870411551, 0.8604365081694361, 1.0)
    def draw(self, context, layout, node, text):
        # Keep internal socket identifiers stable for saved trees and JSON links.
        aliases = ["Mesh","Triangle Mesh"]
        shown = self.label or text
        if shown in aliases:
            shown = "O3D Triangle Mesh"
        # SvSocketCommon prefers self.label over text. Set the display label
        # only for short legacy labels; named A/B/Source/Target remain distinct.
        if self.label and self.label in aliases:
            self.label = shown
        SvSocketCommon.draw(self, context, layout, node, shown)

    def do_flatten(self, data):
        return flatten_data(data, 1, data_types=(TriangleMesh,))

    def do_graft(self, data):
        return graft_data(data, item_level=0, data_types=(TriangleMesh,))

class SvO3RaycastingSceneSocket(NodeSocket, SvSocketCommon):
    """Read-only Open3D spatial acceleration structure."""
    bl_idname = "SvO3RaycastingSceneSocket"
    bl_label = "Open3D Raycasting Scene Socket"
    nesting_level: bpy.props.IntProperty(default=1)
    color = (0.32, 0.65, 0.78, 1.0)

    def draw(self, context, layout, node, text):
        # Keep internal socket identifiers stable for saved trees and JSON links.
        aliases = ["Scene","Mesh"]
        shown = self.label or text
        if shown in aliases:
            shown = "O3D Scene"
        # SvSocketCommon prefers self.label over text. Set the display label
        # only for short legacy labels; named A/B/Source/Target remain distinct.
        if self.label and self.label in aliases:
            self.label = shown
        SvSocketCommon.draw(self, context, layout, node, shown)

    def do_flatten(self, data):
        types = (o3d.t.geometry.RaycastingScene,) if o3d is not None else ()
        return flatten_data(data, 1, data_types=types)

    def do_graft(self, data):
        types = (o3d.t.geometry.RaycastingScene,) if o3d is not None else ()
        return graft_data(data, item_level=0, data_types=types)

class SvO3VoxelGridSocket(NodeSocket, SvSocketCommon):
    """Sparse Open3D voxel grid."""
    bl_idname = "SvO3VoxelGridSocket"
    bl_label = "Open3D Voxel Grid Socket"
    nesting_level: bpy.props.IntProperty(default=1)
    color = (0.36, 0.72, 0.38, 1.0)

    def draw(self, context, layout, node, text):
        # Keep internal socket identifiers stable for saved trees and JSON links.
        aliases = ["Grid","Voxel Grid"]
        shown = self.label or text
        if shown in aliases:
            shown = "O3D Grid"
        # SvSocketCommon prefers self.label over text. Set the display label
        # only for short legacy labels; named A/B/Source/Target remain distinct.
        if self.label and self.label in aliases:
            self.label = shown
        SvSocketCommon.draw(self, context, layout, node, shown)

    def do_flatten(self, data):
        types = (o3d.geometry.VoxelGrid,) if o3d is not None else ()
        return flatten_data(data, 1, data_types=types)

    def do_graft(self, data):
        types = (o3d.geometry.VoxelGrid,) if o3d is not None else ()
        return graft_data(data, item_level=0, data_types=types)

class SvO3PointCloudIndexSocket(NodeSocket, SvSocketCommon):
    """Reusable point cloud spatial index snapshot."""
    bl_idname = "SvO3PointCloudIndexSocket"
    bl_label = "Open3D Point Cloud Index Socket"
    nesting_level: bpy.props.IntProperty(default=1)
    color = (0.85, 0.53, 0.23, 1.0)

    def draw(self, context, layout, node, text):
        # Keep internal socket identifiers stable for saved trees and JSON links.
        aliases = ["Index","Point Cloud"]
        shown = self.label or text
        if shown in aliases:
            shown = "O3D Point Cloud Index"
        # SvSocketCommon prefers self.label over text. Set the display label
        # only for short legacy labels; named A/B/Source/Target remain distinct.
        if self.label and self.label in aliases:
            self.label = shown
        SvSocketCommon.draw(self, context, layout, node, shown)

    def do_flatten(self,data):
        from sverchok_open3d.utils.point_cloud_index import PointCloudSpatialIndex
        return flatten_data(data,1,data_types=(PointCloudSpatialIndex,))

    def do_graft(self,data):
        from sverchok_open3d.utils.point_cloud_index import PointCloudSpatialIndex
        return graft_data(data,item_level=0,data_types=(PointCloudSpatialIndex,))

classes = [
    SvO3PointCloudSocket, SvO3TriangleMeshSocket, SvO3RaycastingSceneSocket, SvO3VoxelGridSocket, SvO3PointCloudIndexSocket
]
register, unregister = bpy.utils.register_classes_factory(classes)
