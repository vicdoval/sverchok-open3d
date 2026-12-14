import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


class SvO3VoxelizeNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Create a sparse voxel grid from points or a triangle surface."""
    bl_idname = 'SvO3VoxelizeNode'
    bl_label = 'Open3D Voxelize'
    bl_icon = 'MESH_CUBE'
    sv_dependencies = ['open3d']

    # Retain the former property so old node trees still deserialize.
    # Input geometry type now determines the native method automatically.
    mode: EnumProperty(items=[('MESH','Mesh','Legacy surface mode'),
        ('POINTS','Point Cloud','Legacy point mode')],
        default='MESH', options={'HIDDEN'})
    voxel_size: FloatProperty(name='Voxel Size', default=.1, min=1e-8, update=updateNode)

    def sv_init(self, context):
        geometry = self.inputs.new('SvStringsSocket','Geometry')
        geometry.label = 'O3D Geometry'
        geometry.nesting_level = 1
        geometry.is_mandatory = True
        s = self.inputs.new('SvStringsSocket','Voxel Size')
        s.prop_name = 'voxel_size'
        s.nesting_level = 1
        s.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3VoxelGridSocket','Grid')

    def sv_update(self):
        socket = self.inputs.get('Geometry')
        if socket is not None and socket.bl_idname != 'SvStringsSocket':
            socket = socket.replace_socket('SvStringsSocket')
            socket.label = 'O3D Geometry'
            socket.nesting_level = 1
            socket.is_mandatory = True

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'list_match')

    def process_data(self, params):
        grids = []
        for geometry, size in zip(*params):
            if not np.isfinite(size) or size <= 0:
                raise ValueError('Voxel Size must be finite and positive')
            if isinstance(geometry,o3d.geometry.TriangleMesh):
                points = np.asarray(geometry.vertices)
                empty = not len(geometry.triangles)
                method = o3d.geometry.VoxelGrid.create_from_triangle_mesh
            elif isinstance(geometry,o3d.geometry.PointCloud):
                points = np.asarray(geometry.points)
                empty = not len(points)
                method = o3d.geometry.VoxelGrid.create_from_point_cloud
            else:
                raise TypeError('Expected an Open3D TriangleMesh or PointCloud')
            if not np.isfinite(points).all():
                raise ValueError('Geometry coordinates must be finite')
            if empty:
                grid = o3d.geometry.VoxelGrid()
                grid.voxel_size = float(size)
            else:
                grid = method(geometry,float(size))
            grids.append(grid)
        return grids

register, unregister = bpy.utils.register_classes_factory((SvO3VoxelizeNode,))
