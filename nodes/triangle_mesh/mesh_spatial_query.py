"""Batched spatial queries against a legacy Open3D triangle mesh."""
import numpy as np
import bpy
from bpy.props import EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def make_scene(mesh):
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    return scene


def as_tensor(vectors):
    return o3d.core.Tensor(np.asarray(vectors, dtype=np.float32).reshape(-1, 3))


class SvO3MeshSpatialQueryNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Distance, signed distance, occupancy or nearest surface point."""
    bl_idname = 'SvO3MeshSpatialQueryNode'
    bl_label = 'Mesh Spatial Query'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def update_sockets(self, context):
        closest = self.mode == 'CLOSEST'
        self.outputs['Values'].hide_safe = closest
        for name in ('Closest Points', 'Face Index', 'UV', 'Normals'):
            self.outputs[name].hide_safe = not closest
        updateNode(self, context)

    mode: EnumProperty(items=[
        ('DISTANCE', 'Distance', 'Unsigned surface distance'),
        ('SIGNED', 'Signed Distance', 'Negative inside watertight mesh'),
        ('OCCUPANCY', 'Occupancy', 'Inside watertight mesh'),
        ('CLOSEST', 'Closest Point', 'Nearest point and triangle information'),
    ], default='DISTANCE', update=update_sockets)
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Points').is_mandatory = True
        self.outputs.new('SvStringsSocket', 'Values')
        self.outputs.new('SvVerticesSocket', 'Closest Points')
        self.outputs.new('SvStringsSocket', 'Face Index')
        self.outputs.new('SvStringsSocket', 'UV')
        self.outputs.new('SvVerticesSocket', 'Normals')
        self.update_sockets(context)

    def draw_buttons(self, context, layout):
        layout.prop(self, 'mode', text='')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(5)]
        scenes = {}
        def convert(value):
            a = value.numpy()
            return a if self.output_numpy else a.tolist()
        for mesh, points in zip(*params):
            row = [[], [], [], [], []]
            if len(points):
                if not len(mesh.triangles):
                    raise ValueError('Spatial query requires a nonempty triangle mesh')
                key = id(mesh)
                if key not in scenes:
                    scenes[key] = make_scene(mesh)
                scene = scenes[key]
                query = as_tensor(points)
                if self.mode == 'CLOSEST':
                    result = scene.compute_closest_points(query)
                    row[1:] = [convert(result[k]) for k in (
                        'points', 'primitive_ids', 'primitive_uvs', 'primitive_normals')]
                else:
                    method = {'DISTANCE': scene.compute_distance,
                              'SIGNED': scene.compute_signed_distance,
                              'OCCUPANCY': scene.compute_occupancy}[self.mode]
                    row[0] = convert(method(query))
            for out, value in zip(outputs, row):
                out.append(value)
        return outputs


register, unregister = bpy.utils.register_classes_factory((SvO3MeshSpatialQueryNode,))
