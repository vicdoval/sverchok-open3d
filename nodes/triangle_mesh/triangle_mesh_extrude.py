import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.mesh_tensor_geometry import geometry_tensor

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'

def vector(node, name, default):
    socket = node.inputs.new('SvVerticesSocket', name)
    socket.use_prop = True
    socket.default_property = default
    socket.nesting_level = 2
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshExtrudeNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Linear or rotational extrusion of open triangle surfaces."""
    bl_idname = 'SvO3TriangleMeshExtrudeNode'
    bl_label = 'Triangle Mesh Extrude'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def update_sockets(self, context):
        if 'Scale' in self.inputs:
            self.inputs['Scale'].hide_safe = self.mode != 'LINEAR'
            for name in ('Angle', 'Resolution', 'Translation'):
                self.inputs[name].hide_safe = self.mode != 'ROTATION'
        updateNode(self, context)

    mode: EnumProperty(items=[('LINEAR','Linear',''), ('ROTATION','Rotation','')],
                       default='LINEAR', update=update_sockets)
    capping: BoolProperty(name='Capping', default=True, update=updateNode)
    scale: FloatProperty(name='Scale', default=1, update=updateNode)
    angle: FloatProperty(name='Angle (Degrees)', default=90, update=updateNode)
    resolution: IntProperty(name='Resolution', default=16, min=1, update=updateNode)
    translation: FloatProperty(name='Translation', default=0, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        vector(self, 'Direction / Axis', (0,0,1))
        for name, prop in [('Scale','scale'), ('Angle','angle'), ('Resolution','resolution'),
                           ('Translation','translation')]:
            scalar(self, name, prop)
        for name in ('Angle','Resolution','Translation'):
            self.inputs[name].hide_safe = True
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')
        layout.prop(self, 'capping')

    def process_data(self, params):
        result = []
        for mesh, direction, scale, angle, resolution, translation in zip(*params):
            direction = np.asarray(direction, dtype=np.float32).reshape(3)
            length = np.linalg.norm(direction.astype(np.float64))
            if not np.isfinite(length) or length == 0:
                raise ValueError('Direction or axis must be finite and nonzero')
            tensor = geometry_tensor(mesh)
            if self.mode == 'LINEAR':
                if not np.isfinite(scale) or scale == 0:
                    raise ValueError('Scale must be finite and nonzero')
                out = tensor.extrude_linear(o3d.core.Tensor(direction), float(scale), self.capping)
            else:
                if (not np.isfinite([angle, resolution, translation]).all()
                        or angle == 0 or resolution < 1 or int(resolution) != resolution):
                    raise ValueError('Invalid rotation extrusion parameters')
                out = tensor.extrude_rotation(float(angle),
                    o3d.core.Tensor((direction / length).astype(np.float32)),
                    int(resolution), float(translation), self.capping)
            result.append(out.to_legacy())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshExtrudeNode,))
