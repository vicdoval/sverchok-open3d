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
from sverchok_open3d.nodes.triangle_mesh.triangle_mesh_separate import extract_components


class SvO3TriangleMeshPartitionNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Partition faces spatially using recursive PCA."""
    bl_idname = 'SvO3TriangleMeshPartitionNode'
    bl_label = 'Triangle Mesh Partition'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    max_faces: IntProperty(name='Max Faces', default=20000, min=1, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        scalar(self, 'Max Faces', 'max_faces')
        self.outputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh')
        self.outputs.new('SvStringsSocket', 'Partition IDs')
        self.outputs.new('SvStringsSocket', 'Face Counts')

    def process_data(self, params):
        parts, labels_out, counts_out = [], [], []
        linked = [socket.is_linked for socket in self.outputs]
        build_meshes = linked[0] or not any(linked)
        for mesh, limit in zip(*params):
            if not np.isfinite(limit) or limit < 1 or int(limit) != limit:
                raise ValueError('Max Faces must be a positive integer')
            if not len(mesh.triangles):
                parts.append([])
                labels_out.append([])
                counts_out.append([])
                continue
            if not np.isfinite(np.asarray(mesh.vertices)).all():
                raise ValueError('Partition requires finite vertices')
            tensor = o3d.t.geometry.TriangleMesh(
                o3d.core.Tensor(np.asarray(mesh.vertices), dtype=o3d.core.Dtype.Float64),
                o3d.core.Tensor(np.asarray(mesh.triangles), dtype=o3d.core.Dtype.Int64))
            tensor.pca_partition(int(limit))
            raw = tensor.triangle.partition_ids.cpu().numpy().reshape(-1)
            _, labels, counts = np.unique(raw, return_inverse=True, return_counts=True)
            parts.append(extract_components(mesh, labels, counts) if build_meshes else [])
            labels_out.append(labels.tolist())
            counts_out.append(counts.tolist())
        return parts, labels_out, counts_out

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshPartitionNode,))
