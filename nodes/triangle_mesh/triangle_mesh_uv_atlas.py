import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
import copy
from sverchok_open3d.utils.mesh_tensor_geometry import geometry_tensor

def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshUVAtlasNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Generate per-corner UVs without changing source topology."""
    bl_idname = 'SvO3TriangleMeshUVAtlasNode'
    bl_label = 'Triangle Mesh UV Atlas'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    size: IntProperty(name='Size', default=512, min=16, update=updateNode)
    gutter: FloatProperty(name='Gutter', default=1.0, min=0, update=updateNode)
    stretch: FloatProperty(name='Max Stretch', default=1/6, min=0, max=1, update=updateNode)
    partitions: IntProperty(name='Parallel Partitions', default=1, min=1, update=updateNode)
    threads: IntProperty(name='Threads', default=0, min=0, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        for name, prop in [('Size','size'), ('Gutter','gutter'), ('Max Stretch','stretch'),
                           ('Parallel Partitions','partitions')]:
            scalar(self, name, prop)
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvStringsSocket', 'Actual Stretch')
        self.outputs.new('SvStringsSocket', 'Charts')
        self.outputs.new('SvStringsSocket', 'Partitions')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        layout.prop(self, 'threads')

    def process_data(self, params):
        meshes, stretches, charts, partitions = [], [], [], []
        for mesh, size, gutter, stretch, count in zip(*params):
            if (not np.isfinite([size, gutter, stretch, count]).all()
                    or size < 16 or int(size) != size or gutter < 0
                    or gutter * 2 >= size or not 0 <= stretch <= 1
                    or count < 1 or int(count) != count):
                raise ValueError('Invalid UV atlas parameters')
            tensor = geometry_tensor(mesh)
            if not mesh.is_edge_manifold() or not mesh.is_vertex_manifold():
                raise ValueError('UV Atlas requires a manifold mesh')
            actual, chart_count, partition_count = tensor.compute_uvatlas(
                size=int(size), gutter=float(gutter), max_stretch=float(stretch),
                parallel_partitions=int(count), nthreads=self.threads)
            # UVs correspond to the existing triangle corners. Verify topology
            # before copying to the original double-precision geometry.
            if not np.array_equal(tensor.triangle.indices.numpy(), np.asarray(mesh.triangles)):
                raise RuntimeError('UV Atlas changed triangle indices unexpectedly')
            uv = tensor.triangle.texture_uvs.numpy().reshape(-1, 2)
            if len(uv) != 3 * len(mesh.triangles) or not np.isfinite(uv).all():
                raise RuntimeError('UV Atlas returned invalid triangle UVs')
            result = copy.deepcopy(mesh)
            result.triangle_uvs = o3d.utility.Vector2dVector(uv.astype(np.float64))
            meshes.append(result)
            stretches.append(float(actual))
            charts.append(int(chart_count))
            partitions.append(int(partition_count))
        return meshes, stretches, charts, partitions

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshUVAtlasNode,))
