
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty
from mathutils import Matrix
import copy
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, fullList
from sverchok.utils.sv_logging import sv_logger
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import triangle_mesh_viewer_map


class SvO3TriangleMeshSharpenNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Triangle Mesh Sharpen
    Tooltip: Open3d Triangle Mesh Sharpen
    """
    bl_idname = 'SvO3TriangleMeshSharpenNode'
    bl_label = 'Triangle Mesh Sharpen'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    
    viewer_map = triangle_mesh_viewer_map

    scope: EnumProperty(name='Filter Scope', items=[('All','All',''), ('Vertex','Vertices',''),
                        ('Color','Colors',''), ('Normal','Normals','')], default='All', update=updateNode)

    iterations: IntProperty(
        name="Iterations",
        default=1,
        min=0,
        update=updateNode)
    strength: FloatProperty(
        name="Strength",
        default=1,
        update=updateNode)


    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh").is_mandatory = True
        self.inputs.new('SvStringsSocket', "Iterations").prop_name = 'iterations'
        self.inputs.new('SvStringsSocket', "Strength").prop_name = 'strength'

        for s in self.inputs[1:]:
            s.nesting_level = 1
            s.pre_processing = 'ONE_ITEM'


        self.outputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")

    def draw_buttons(self, context, layout):
        layout.prop(self, 'scope')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')


    def rclick_menu(self, context, layout):
        layout.prop_menu_enum(self, "list_match", text="List Match")


    def process_data(self, params):

        mesh_out = []

        for mesh, iterations, strength in zip(*params):
            if not np.isfinite(iterations) or iterations < 0 or int(iterations) != iterations:
                raise ValueError('Iterations must be a nonnegative integer')
            mesh_new = copy.deepcopy(mesh)
            if iterations and len(mesh.triangles):
                if not np.isfinite(strength):
                    raise ValueError('Strength must be finite')
                filtered = mesh.filter_sharpen(number_of_iterations=int(iterations),
                                               strength=float(strength),
                                               filter_scope=getattr(o3d.geometry.FilterScope,self.scope))
                if self.scope in ('All','Vertex'):
                    mesh_new.vertices = filtered.vertices
                    if mesh.has_triangle_normals():
                        mesh_new.compute_triangle_normals()
                if self.scope in ('All','Color') and mesh.has_vertex_colors():
                    mesh_new.vertex_colors = filtered.vertex_colors
                if self.scope in ('All','Normal') and mesh.has_vertex_normals():
                    mesh_new.vertex_normals = filtered.vertex_normals
            mesh_out.append(mesh_new)


        return mesh_out

def register():
    bpy.utils.register_class(SvO3TriangleMeshSharpenNode)

def unregister():
    bpy.utils.unregister_class(SvO3TriangleMeshSharpenNode)
