
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty
from mathutils import Matrix
import copy
import sverchok
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, fullList
from sverchok.utils.sv_logging import sv_logger
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import triangle_mesh_viewer_map


class SvO3TriangleMeshSimplifyNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: O3D Mesh Sampling
    Tooltip: Points over Open3d mesh. Mesh to Point Cloud
    """
    bl_idname = 'SvO3TriangleMeshSimplifyNode'
    bl_label = 'Triangle Mesh Simplify'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    
    viewer_map = triangle_mesh_viewer_map
    methods = [
        ('quadric_decimation', "Quadric Decimation", "Quadric Decimation", 0),
        ('vertex_clustering', "Vertex Clustering", "Vertex Clustering", 1),
        ('merge_by_distance', "Merge By Distance", "Merge By Distance", 2),
        ('tensor_decimation', "Quadric Decimation (Tensor)", "CPU reduction with optional volume preservation; geometry only", 3),
    ]
    contraction_methods = [
        ('Average', "Average", "The vertex positions are computed by the averaging", 0),
        ('Quadric', "Quadric", "The vertex positions are computed by minimizing the distance to the adjacent triangle planes", 1),
    ]
    def update_sockets_and_update(self, context):
        self.update_sockets()
        updateNode(self, context)
    def update_sockets(self):
        self.inputs['Triangle Number'].hide_safe = self.method != 'quadric_decimation'
        self.inputs['Boundary Weight'].hide_safe = self.method != 'quadric_decimation'
        self.inputs['Voxel Size'].hide_safe = self.method != 'vertex_clustering'
        self.inputs['Distance'].hide_safe = self.method != 'merge_by_distance'
        self.inputs['Maximum Error'].hide_safe = self.method != 'quadric_decimation' or not self.limit_error
        self.inputs['Reduction'].hide_safe = self.method != 'tensor_decimation'
    method: EnumProperty(
        name="Method",
        items=methods,
        default='quadric_decimation',
        update=update_sockets_and_update)
    limit_error: BoolProperty(name='Limit Error', default=False, update=update_sockets_and_update)
    maximum_error: FloatProperty(name='Maximum Error', default=1.0, min=0, update=updateNode)
    reduction: FloatProperty(name='Reduction', default=0.5, min=0, max=0.999999, update=updateNode)
    preserve_volume: BoolProperty(name='Preserve Volume', default=True, update=updateNode)

    target_number_of_triangles: IntProperty(
        name="Triangle Number",
        default=100,
        update=updateNode)
    boundary_weight: FloatProperty(
        name="Boundary Weight",
        default=1,
        update=updateNode)
    voxel_size: FloatProperty(
        name="Voxel Size",
        description='The size of the voxel within vertices are pooled',
        default=5,
        update=updateNode)
    distance: FloatProperty(
        name="Distance",
        description='Vertices under this distance will be merged',
        default=0.1,
        update=updateNode)
    contraction: EnumProperty(
        name="Contraction Method",
        items=contraction_methods,
        default='Average',
        update=updateNode)


    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh").is_mandatory = True
        self.inputs.new('SvStringsSocket', "Triangle Number").prop_name = 'target_number_of_triangles'
        self.inputs.new('SvStringsSocket', "Boundary Weight").prop_name = 'boundary_weight'
        self.inputs.new('SvStringsSocket', "Voxel Size").prop_name = 'voxel_size'
        self.inputs.new('SvStringsSocket', "Distance").prop_name = 'distance'
        self.inputs.new('SvStringsSocket', 'Maximum Error').prop_name = 'maximum_error'
        self.inputs.new('SvStringsSocket', 'Reduction').prop_name = 'reduction'
        for s in self.inputs[1:]:
            s.nesting_level = 1
            s.pre_processing = 'ONE_ITEM'
        self.update_sockets()
        self.outputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")

    def draw_buttons(self, context, layout):
        layout.prop(self, 'method')
        if self.method == 'vertex_clustering':
            layout.prop(self, 'contraction')
        elif self.method == 'quadric_decimation':
            layout.prop(self, 'limit_error')
        elif self.method == 'tensor_decimation':
            layout.prop(self, 'preserve_volume')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        self.draw_buttons(context, layout)

    def rclick_menu(self, context, layout):
        layout.prop_menu_enum(self, "list_match", text="List Match")


    def process_data(self, params):

        mesh_out = []

        # Direct callers of the previous five-input signature keep the old defaults.
        if len(params) == 5:
            params = [*params, [self.maximum_error]*len(params[0]), [self.reduction]*len(params[0])]
        for mesh, num_of_triangles, boundary_weight, voxel_size, distance, max_error, reduction in zip(*params):
            if not len(mesh.triangles):
                mesh_out.append(o3d.geometry.TriangleMesh(mesh))
                continue
            if self.method == 'quadric_decimation':
                if not np.isfinite(num_of_triangles) or num_of_triangles < 1 or num_of_triangles != int(num_of_triangles):
                    raise ValueError('Triangle Number must be a positive integer')
                if not np.isfinite(boundary_weight) or boundary_weight < 0:
                    raise ValueError('Boundary Weight must be finite and nonnegative')
                if self.limit_error and (not np.isfinite(max_error) or max_error < 0):
                    raise ValueError('Maximum Error must be finite and nonnegative')
                mesh_new = mesh.simplify_quadric_decimation(int(num_of_triangles),
                    maximum_error=float(max_error) if self.limit_error else float('inf'),
                    boundary_weight=float(boundary_weight))

            elif self.method == 'tensor_decimation':
                if not np.isfinite(reduction) or not 0 <= reduction < 1:
                    raise ValueError('Reduction must be in [0,1)')
                if reduction == 0:
                    mesh_new = copy.deepcopy(mesh)
                else:
                    from sverchok_open3d.utils.mesh_tensor_geometry import geometry_tensor
                    mesh_new = geometry_tensor(mesh).simplify_quadric_decimation(
                        float(reduction), self.preserve_volume).to_legacy()

            elif self.method == 'vertex_clustering':
                if self.contraction == 'Average':
                    contraction = o3d.geometry.SimplificationContraction.Average
                else:
                    contraction = o3d.geometry.SimplificationContraction.Quadric
                if not np.isfinite(voxel_size) or voxel_size <= 0:
                    raise ValueError('Voxel Size must be finite and positive')
                mesh_new = mesh.simplify_vertex_clustering(float(voxel_size), contraction=contraction)
            else:
                if not np.isfinite(distance) or distance <= 0:
                    raise ValueError('Distance must be finite and positive')
                # Unlike the simplification operations above, merging mutates its mesh.
                mesh_new = o3d.geometry.TriangleMesh(mesh)
                mesh_new.merge_close_vertices(float(distance))
                mesh_new = mesh_new.remove_degenerate_triangles()
                mesh_new = mesh_new.remove_duplicated_triangles()
            mesh_out.append(mesh_new)


        return mesh_out

def register():
    bpy.utils.register_class(SvO3TriangleMeshSimplifyNode)

def unregister():
    bpy.utils.unregister_class(SvO3TriangleMeshSimplifyNode)
