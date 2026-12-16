import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshPrimitivesNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Create Platonic triangle meshes and Mobius strips."""
    bl_idname = 'SvO3TriangleMeshPrimitivesNode'
    bl_label = 'Triangle Mesh Primitives'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def update_sockets(self, context):
        if 'Width' in self.inputs:
            for name in ('Width','Length Split','Width Split','Twists','Flatness','Scale'):
                self.inputs[name].hide_safe = self.mode != 'MOBIUS'
        updateNode(self, context)

    mode: EnumProperty(items=[('TETRA','Tetrahedron',''),('OCTA','Octahedron',''),
                              ('ICOSA','Icosahedron',''),('MOBIUS','Mobius Strip','')],
                       default='TETRA', update=update_sockets)
    radius: FloatProperty(name='Radius', default=1, min=0, update=updateNode)
    width_strip: FloatProperty(name='Width', default=1, min=0, update=updateNode)
    length_split: IntProperty(name='Length Split', default=70, min=3, update=updateNode)
    width_split: IntProperty(name='Width Split', default=15, min=2, update=updateNode)
    twists: IntProperty(name='Twists', default=1, min=0, update=updateNode)
    flatness: FloatProperty(name='Flatness', default=1, min=0, update=updateNode)
    scale: FloatProperty(name='Scale', default=1, min=0, update=updateNode)
    create_uv: BoolProperty(name='Create UV Map', default=False, update=updateNode)

    def sv_init(self, context):
        for name, prop in [('Radius','radius'),('Width','width_strip'),
                           ('Length Split','length_split'),('Width Split','width_split'),
                           ('Twists','twists'),('Flatness','flatness'),('Scale','scale')]:
            scalar(self, name, prop)
            self.inputs[name].hide_safe = name != 'Radius'
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')
        if self.mode != 'MOBIUS':
            layout.prop(self, 'create_uv')

    def process_data(self, params):
        meshes = []
        factory = o3d.geometry.TriangleMesh
        for radius, width, length, across, twists, flatness, scale in zip(*params):
            if not np.isfinite(radius) or radius <= 0:
                raise ValueError('Radius must be positive and finite')
            if self.mode == 'MOBIUS':
                if (not np.isfinite([width, length, across, twists, flatness, scale]).all()
                        or width <= 0 or flatness <= 0 or scale <= 0
                        or length < 3 or across < 2 or twists < 0
                        or any(int(v) != v for v in (length, across, twists))
                        or length * across > 2_000_000):
                    raise ValueError('Invalid Mobius parameters or excessive vertex count')
                # Positional radius avoids the historical Python binding typo "raidus".
                mesh = factory.create_mobius(int(length), int(across), int(twists),
                                             float(radius), float(flatness), float(width), float(scale))
            else:
                method = {'TETRA':'create_tetrahedron', 'OCTA':'create_octahedron',
                          'ICOSA':'create_icosahedron'}[self.mode]
                mesh = getattr(factory, method)(float(radius), self.create_uv)
            meshes.append(mesh)
        return meshes

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshPrimitivesNode,))
