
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

class SvO3TriangleMeshSmoothNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Triangle Mesh Smooth
    Tooltip: Open3d Triangle Mesh Smooth
    """
    bl_idname = 'SvO3TriangleMeshSmoothNode'
    bl_label = 'Triangle Mesh Smooth'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    
    viewer_map = triangle_mesh_viewer_map

    methods = [
        ('simple', "Simple", "Smooth mesh using simple algorithm", 0),
        ('laplacian', "Laplacian", "Smooth mesh using laplacian algorithm", 1),
        ('taubin', "Taubin", "Smooth mesh using Taubin algorithm", 2),
    ]

    def update_sockets(self, context):
        if 'Lambda' in self.inputs:
            self.inputs['Lambda'].hide_safe = self.method == 'simple'
            self.inputs['Mu'].hide_safe = self.method != 'taubin'
        updateNode(self, context)

    scope: EnumProperty(name='Filter Scope', items=[('All','All',''), ('Vertex','Vertices',''), ('Color','Colors',''), ('Normal','Normals','')], default='All', update=updateNode)

    method: EnumProperty(
        name="Method",
        items=methods,
        default='simple',
        update=update_sockets)
    iterations: IntProperty(
        name="Iterations",
        default=1,
        min=0,
        update=updateNode)
    filter_lambda: FloatProperty(
            name="Lambda",
            default=0.5,
            update=updateNode)
    filter_mu: FloatProperty(
            name="Mu",
            default=-0.53,
            update=updateNode)




    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh").is_mandatory = True
        self.inputs.new('SvStringsSocket', "Iterations").prop_name = 'iterations'
        self.inputs.new('SvStringsSocket', "Lambda").prop_name = 'filter_lambda'
        self.inputs.new('SvStringsSocket', "Mu").prop_name = 'filter_mu'
        for s in self.inputs[1:]:
            s.nesting_level = 1
            s.pre_processing = 'ONE_ITEM'
        self.inputs['Lambda'].hide_safe=True
        self.inputs['Mu'].hide_safe=True

        self.outputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")

    def draw_buttons(self, context, layout):
        layout.prop(self, 'method')
        layout.prop(self, 'scope')


    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        self.draw_buttons(context, layout)

    def rclick_menu(self, context, layout):
        layout.prop_menu_enum(self, "list_match", text="List Match")


    def process_data(self, params):

        mesh_out = []

        for mesh, iterations, filter_lambda, filter_mu in zip(*params):
            if not np.isfinite(iterations) or iterations < 0 or int(iterations) != iterations:
                raise ValueError('Iterations must be a nonnegative integer')
            mesh_new = copy.deepcopy(mesh)
            if iterations and len(mesh.triangles):
                if self.method != 'simple' and not np.isfinite(filter_lambda):
                    raise ValueError('Lambda must be finite')
                if self.method == 'taubin' and not np.isfinite(filter_mu):
                    raise ValueError('Mu must be finite')
                scope = getattr(o3d.geometry.FilterScope, self.scope)
                options = dict(number_of_iterations=int(iterations), filter_scope=scope)
                if self.method == 'simple':
                    filtered = mesh.filter_smooth_simple(**options)
                elif self.method == 'laplacian':
                    filtered = mesh.filter_smooth_laplacian(lambda_filter=float(filter_lambda), **options)
                else:
                    filtered = mesh.filter_smooth_taubin(lambda_filter=float(filter_lambda), mu=float(filter_mu), **options)
                # Filters preserve topology. Copy only the selected vertex data
                # back to the original Legacy copy so UV/material data survive.
                if self.scope in ('All', 'Vertex'):
                    mesh_new.vertices = filtered.vertices
                    if mesh.has_triangle_normals():
                        mesh_new.compute_triangle_normals()
                if self.scope in ('All', 'Color') and mesh.has_vertex_colors():
                    mesh_new.vertex_colors = filtered.vertex_colors
                if self.scope in ('All', 'Normal') and mesh.has_vertex_normals():
                    mesh_new.vertex_normals = filtered.vertex_normals
            mesh_out.append(mesh_new)


        return mesh_out

def register():
    bpy.utils.register_class(SvO3TriangleMeshSmoothNode)

def unregister():
    bpy.utils.unregister_class(SvO3TriangleMeshSmoothNode)
