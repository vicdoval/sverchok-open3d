import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
import copy


class SvO3TriangleMeshPaintNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Paint an independent mesh with a uniform vertex color."""
    bl_idname = 'SvO3TriangleMeshPaintNode'
    bl_label = 'Triangle Mesh Paint'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    color: FloatVectorProperty(name='Color', subtype='COLOR', size=4,
                              default=(0.8,0.8,0.8,1), min=0, max=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        socket = self.inputs.new('SvColorSocket', 'Color')
        socket.prop_name = 'color'
        socket.nesting_level = 2
        socket.pre_processing = 'ONE_ITEM'
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def process_data(self, params):
        meshes = []
        for mesh, color in zip(*params):
            rgb = np.asarray(color, dtype=np.float64).reshape(-1)
            if len(rgb) not in (3,4) or not np.isfinite(rgb).all() or np.any(rgb[:3]<0) or np.any(rgb[:3]>1):
                raise ValueError('Color must be finite RGB/RGBA with RGB in [0,1]')
            result = copy.deepcopy(mesh)
            result.paint_uniform_color(rgb[:3])
            meshes.append(result)
        return meshes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshPaintNode,))
