import bpy
import numpy as np
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from bpy.props import IntProperty, FloatProperty
from sverchok.data_structure import updateNode


def scalar(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


class SvO3TriangleMeshCompareNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Compare triangle mesh surfaces with sampled distance metrics."""
    bl_idname = 'SvO3TriangleMeshCompareNode'
    bl_label = 'Triangle Mesh Compare'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    samples: IntProperty(name='Samples', default=10000, min=1, update=updateNode)
    radius: FloatProperty(name='F-Score Radius', default=0.01, min=0, precision=5, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh A').is_mandatory = True
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh B').is_mandatory = True
        scalar(self, 'Samples', 'samples')
        scalar(self, 'F-Score Radius', 'radius')
        for name in ('Chamfer Distance', 'Hausdorff Distance', 'F-Score'):
            self.outputs.new('SvStringsSocket', name)

    def process_data(self, params):
        result = [[], [], []]
        metric = o3d.t.geometry.Metric
        for a, b, samples, radius in zip(*params):
            if not np.isfinite(samples) or samples < 1 or int(samples) != samples:
                raise ValueError('Samples must be a positive integer')
            if not np.isfinite(radius) or radius <= 0:
                raise ValueError('F-Score radius must be positive and finite')
            for mesh in (a, b):
                if not len(mesh.triangles) or not np.isfinite(np.asarray(mesh.vertices)).all():
                    raise ValueError('Compare requires finite nonempty triangle meshes')
                area = mesh.get_surface_area()
                if not np.isfinite(area) or area <= 0:
                    raise ValueError('Compare requires positive finite surface area')
            # Convert only positions and triangles; no attributes are modified or lost on the inputs.
            def geometry(mesh):
                return o3d.t.geometry.TriangleMesh(
                    o3d.core.Tensor(np.asarray(mesh.vertices), dtype=o3d.core.Dtype.Float32),
                    o3d.core.Tensor(np.asarray(mesh.triangles), dtype=o3d.core.Dtype.Int64))
            options = o3d.t.geometry.MetricParameters(
                fscore_radius=[float(radius)], n_sampled_points=int(samples))
            values = geometry(a).compute_metrics(
                geometry(b), [metric.ChamferDistance, metric.HausdorffDistance, metric.FScore], options)
            for out, value in zip(result, values.cpu().numpy().reshape(-1)):
                out.append(float(value))
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshCompareNode,))
