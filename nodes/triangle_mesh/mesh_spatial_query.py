"""Batched spatial queries against a legacy Open3D triangle mesh."""
import numpy as np
import bpy
from bpy.props import EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


from sverchok_open3d.utils.spatial_validation import finite_float32


def make_combined_scene(meshes):
    """Build a snapshot whose geometry IDs equal the input mesh indices."""
    scene = o3d.t.geometry.RaycastingScene()
    for index, mesh in enumerate(meshes):
        if not isinstance(mesh, o3d.geometry.TriangleMesh):
            raise TypeError('Expected an Open3D triangle mesh')
        if not len(mesh.triangles):
            raise ValueError(f'Mesh {index} has no triangles')
        vertices = finite_float32(np.asarray(mesh.vertices),'Mesh vertices')
        triangles = np.asarray(mesh.triangles)
        if triangles.min()<0 or triangles.max()>=len(vertices):
            raise ValueError(f'Mesh {index} triangle index out of bounds')
        geometry_id = scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        if geometry_id != index:
            raise RuntimeError('Unexpected Open3D geometry ID')
    return scene


def make_scene(mesh):
    return make_combined_scene([mesh])


def resolve_scene(geometry, scenes):
    if isinstance(geometry, o3d.t.geometry.RaycastingScene):
        return geometry
    if not isinstance(geometry, o3d.geometry.TriangleMesh):
        raise TypeError('Expected an Open3D triangle mesh or raycasting scene')
    if not len(geometry.triangles):
        raise ValueError('Spatial query requires a nonempty triangle mesh')
    key = id(geometry)
    if key not in scenes:
        scenes[key] = make_scene(geometry)
    return scenes[key]


def update_geometry_input(node, context):
    socket = node.inputs.get('O3D Triangle Mesh') or node.inputs.get('O3D Scene')
    if socket is not None:
        kind = 'SvO3RaycastingSceneSocket' if node.geometry_mode == 'SCENE' else 'SvO3TriangleMeshSocket'
        if socket.bl_idname != kind:
            socket = socket.replace_socket(kind, 'O3D Scene' if node.geometry_mode == 'SCENE' else 'O3D Triangle Mesh')
            socket.is_mandatory = True
    updateNode(node, context)


def as_tensor(vectors):
    return o3d.core.Tensor(finite_float32(vectors,'Query points').reshape(-1,3))


class SvO3MeshSpatialQueryNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Distance, signed distance, occupancy or nearest surface point."""
    bl_idname = 'SvO3MeshSpatialQueryNode'
    bl_label = 'Triangle Mesh Spatial Query'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']

    def update_sockets(self, context):
        closest = self.mode == 'CLOSEST'
        self.outputs['Values'].hide_safe = closest
        for name in ('Closest Points', 'Face Index', 'UV', 'Normals', 'Mesh Index'):
            self.outputs[name].hide_safe = not closest
        updateNode(self, context)

    mode: EnumProperty(items=[
        ('DISTANCE', 'Distance', 'Unsigned surface distance'),
        ('SIGNED', 'Signed Distance', 'Negative inside watertight mesh'),
        ('OCCUPANCY', 'Occupancy', 'Inside watertight mesh'),
        ('CLOSEST', 'Closest Point', 'Nearest point and triangle information'),
    ], default='DISTANCE', update=update_sockets)
    geometry_mode: EnumProperty(name='Geometry', items=[
        ('MESH', 'Mesh', 'Build a scene from a mesh'),
        ('SCENE', 'Scene', 'Reuse a prebuilt raycasting scene'),
    ], default='MESH', update=update_geometry_input)
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Points').is_mandatory = True
        self.outputs.new('SvStringsSocket', 'Values')
        self.outputs.new('SvVerticesSocket', 'Closest Points')
        self.outputs.new('SvStringsSocket', 'Face Index')
        self.outputs.new('SvStringsSocket', 'UV')
        self.outputs.new('SvVerticesSocket', 'Normals')
        self.outputs.new('SvStringsSocket', 'Mesh Index')
        self.update_sockets(context)

    def draw_buttons(self, context, layout):
        layout.prop(self, 'geometry_mode', expand=True)
        layout.prop(self, 'mode', text='')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(6)]
        scenes = {}
        def convert(value):
            a = value.numpy()
            return a if self.output_numpy else a.tolist()
        for mesh, points in zip(*params):
            row = [[], [], [], [], [], []]
            if len(points):
                scene = resolve_scene(mesh, scenes)
                query = as_tensor(points)
                if self.mode == 'CLOSEST':
                    result = scene.compute_closest_points(query)
                    row[1:] = [convert(result[k]) for k in (
                        'points', 'primitive_ids', 'primitive_uvs', 'primitive_normals', 'geometry_ids')]
                else:
                    method = {'DISTANCE': scene.compute_distance,
                              'SIGNED': scene.compute_signed_distance,
                              'OCCUPANCY': scene.compute_occupancy}[self.mode]
                    row[0] = convert(method(query))
            for out, value in zip(outputs, row):
                out.append(value)
        return outputs


register, unregister = bpy.utils.register_classes_factory((SvO3MeshSpatialQueryNode,))
