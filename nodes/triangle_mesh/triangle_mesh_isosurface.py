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

def vector(node, name, default):
    socket = node.inputs.new('SvVerticesSocket', name)
    socket.use_prop = True
    socket.default_property = default
    socket.nesting_level = 2
    socket.pre_processing = 'ONE_ITEM'

MAX_SAMPLES = 8_000_000
BATCH_SIZE = 262144


def extract_isosurface(field, lower, upper, resolution, level):
    lower = np.asarray(lower, dtype=np.float64).reshape(3)
    upper = np.asarray(upper, dtype=np.float64).reshape(3)
    res = np.asarray(resolution, dtype=np.float64).reshape(3)
    if (not np.isfinite([lower, upper, res]).all() or np.any(upper <= lower)
            or np.any(res < 2) or np.any(res != np.floor(res))
            or np.any(res > MAX_SAMPLES) or not np.isfinite(level)):
        raise ValueError('Invalid bounds, sample resolution or contour value')
    nx, ny, nz = map(int, res)
    total = nx * ny * nz
    if total > MAX_SAMPLES:
        raise ValueError('Isosurface exceeds the 8 million sample limit')
    step = (upper - lower) / (res - 1)
    values = np.empty(total, dtype=np.float32)
    # Open3D volume indexing is [z,y,x], with x varying fastest.
    for start in range(0, total, BATCH_SIZE):
        end = min(start + BATCH_SIZE, total)
        index = np.arange(start, end)
        z, remainder = np.divmod(index, nx * ny)
        y, x = np.divmod(remainder, nx)
        samples = field.evaluate_grid(lower[0] + x*step[0],
                                      lower[1] + y*step[1],
                                      lower[2] + z*step[2])
        values[start:end] = np.asarray(samples).reshape(-1)
    if not np.isfinite(values).all():
        raise ValueError('Field samples must be finite Float32 values')
    if not values.min() < level < values.max():
        return o3d.geometry.TriangleMesh()
    tensor = o3d.t.geometry.TriangleMesh.create_isosurfaces(
        o3d.core.Tensor(values.reshape(nz, ny, nx)), [float(level)])
    mesh = tensor.to_legacy()
    np.asarray(mesh.vertices)[:] = np.asarray(mesh.vertices) * step + lower
    # Native normals, if present, refer to index space.
    if len(mesh.triangles):
        mesh.compute_vertex_normals()
    return mesh


class SvO3TriangleMeshIsosurfaceNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract an isosurface from a Sverchok scalar field."""
    bl_idname = 'SvO3TriangleMeshIsosurfaceNode'
    bl_label = 'Triangle Mesh Isosurface'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    resolution_x: IntProperty(name='Samples X', default=64, min=2, update=updateNode)
    resolution_y: IntProperty(name='Samples Y', default=64, min=2, update=updateNode)
    resolution_z: IntProperty(name='Samples Z', default=64, min=2, update=updateNode)
    level: FloatProperty(name='Iso Value', default=0, update=updateNode)

    def sv_init(self, context):
        field = self.inputs.new('SvScalarFieldSocket', 'Field')
        field.is_mandatory = True
        field.nesting_level = 1
        vector(self, 'Min', (-1,-1,-1))
        vector(self, 'Max', (1,1,1))
        for name, prop in [('Samples X','resolution_x'),('Samples Y','resolution_y'),
                           ('Samples Z','resolution_z'),('Iso Value','level')]:
            scalar(self, name, prop)
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')

    def pre_setup(self):
        # Also correct sockets stored in .blend files created before this fix.
        self.inputs['Field'].nesting_level = 1

    def process_data(self, params):
        return [extract_isosurface(field, lo, hi, (nx,ny,nz), level)
                for field, lo, hi, nx, ny, nz, level in zip(*params)]

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshIsosurfaceNode,))
