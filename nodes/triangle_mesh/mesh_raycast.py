"""Batched spatial queries against a legacy Open3D triangle mesh."""
import numpy as np
import bpy
from bpy.props import EnumProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


from .mesh_spatial_query import resolve_scene, update_geometry_input

class SvO3MeshRaycastNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Cast batches of rays; distances are ray parameters, not normalized."""
    bl_idname = 'SvO3MeshRaycastNode'
    bl_label = 'Mesh Raycast'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry', items=[
        ('MESH', 'Mesh', 'Build a scene from a mesh'),
        ('SCENE', 'Scene', 'Reuse a prebuilt raycasting scene'),
    ], default='MESH', update=update_geometry_input)
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Origins').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Directions').is_mandatory = True
        for socket, name in [('SvStringsSocket', 'Hit'), ('SvVerticesSocket', 'Position'),
                             ('SvStringsSocket', 'Distance'), ('SvStringsSocket', 'Face Index'),
                             ('SvVerticesSocket', 'Normals'), ('SvStringsSocket', 'UV'),
                             ('SvStringsSocket', 'Mesh Index')]:
            self.outputs.new(socket, name)

    def draw_buttons(self, context, layout):
        layout.prop(self, 'geometry_mode', expand=True)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(7)]
        scenes = {}
        for mesh, origins, directions in zip(*params):
            if not len(origins) or not len(directions):
                for out in outputs:
                    out.append([])
                continue
            from sverchok.data_structure import list_match_func
            origins, directions = list_match_func[self.list_match]([origins, directions])
            origins = np.asarray(origins, dtype=np.float32).reshape(-1, 3)
            directions = np.asarray(directions, dtype=np.float32).reshape(-1, 3)
            if np.any(np.linalg.norm(directions, axis=1) == 0):
                raise ValueError('Ray directions must be nonzero')
            scene = resolve_scene(mesh, scenes)
            result = scene.cast_rays(o3d.core.Tensor(np.concatenate((origins, directions), axis=1)))
            t = result['t_hit'].numpy()
            hit = np.isfinite(t)
            pos = np.full_like(origins, np.nan)
            pos[hit] = origins[hit] + directions[hit] * t[hit, None]
            ids = result['primitive_ids'].numpy().astype(np.int64)
            ids[~hit] = -1
            mesh_ids = result['geometry_ids'].numpy().astype(np.int64)
            mesh_ids[~hit] = -1
            row = [hit, pos, t, ids, result['primitive_normals'].numpy(), result['primitive_uvs'].numpy(), mesh_ids]
            for out, value in zip(outputs, row):
                out.append(value if self.output_numpy else value.tolist())
        return outputs


register, unregister = bpy.utils.register_classes_factory((SvO3MeshRaycastNode,))
