"""List all ray intersections, retaining per-ray and per-mesh identities."""
import bpy
import numpy as np
from bpy.props import BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, list_match_func
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .mesh_spatial_query import resolve_scene, update_geometry_input
from sverchok_open3d.utils.spatial_validation import finite_float32, ray_tensor
from bpy.props import EnumProperty


def format_intersections(result, origins, directions, output_numpy):
    """Sort all intersections once, then split views by ray, including empty rays."""
    splits = result['ray_splits'].numpy().astype(np.int64)
    counts = np.diff(splits)
    t = result['t_hit'].numpy()
    faces = result['primitive_ids'].numpy().astype(np.int64)
    meshes = result['geometry_ids'].numpy().astype(np.int64)
    uv = result['primitive_uvs'].numpy()
    # Open3D groups hits by ray. Lexsort preserves the original order at ties.
    ray_ids = np.repeat(np.arange(len(counts),dtype=np.int64),counts)
    order = np.lexsort((t,ray_ids))
    t = t[order]
    ids = ray_ids[order]
    positions = origins[ids] + t[:,None]*directions[ids]
    arrays = (positions,t,faces[order],meshes[order],uv[order])
    if output_numpy:
        return [counts,*[list(np.split(a,splits[1:-1])) if len(counts) else [] for a in arrays]]
    # Convert whole buffers once; slice the outer Python lists without per-ray NumPy calls.
    row = [counts.tolist()]
    for a in arrays:
        values = a.tolist()
        row.append([values[start:end] for start,end in zip(splits[:-1],splits[1:])])
    return row


class SvO3MeshRaycastAllNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """All surface hits along each ray, sorted by ray parameter."""
    bl_idname = 'SvO3MeshRaycastAllNode'
    bl_label = 'Triangle Mesh Raycast All Intersections'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry', items=[
        ('MESH', 'Mesh', 'Build a scene from a mesh'),
        ('SCENE', 'Scene', 'Reuse a prebuilt scene'),
    ], default='MESH', update=update_geometry_input)
    output_numpy: BoolProperty(name='Output NumPy', default=False, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket', 'O3D Triangle Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Origins').is_mandatory = True
        self.inputs.new('SvVerticesSocket', 'Directions').is_mandatory = True
        for kind, name in [('SvStringsSocket','Count'), ('SvVerticesSocket','Positions'),
                           ('SvStringsSocket','Distances'), ('SvStringsSocket','Face Indices'),
                           ('SvStringsSocket','Mesh Indices'), ('SvStringsSocket','UV')]:
            self.outputs.new(kind, name)

    def draw_buttons(self, context, layout):
        layout.prop(self, 'geometry_mode', expand=True)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'output_numpy')
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(6)]
        scenes = {}
        for geometry, origins, directions in zip(*params):
            if not len(origins) or not len(directions):
                for out in outputs:
                    out.append([])
                continue
            origins, directions = list_match_func[self.list_match]([origins, directions])
            origins = finite_float32(origins,'Ray origins').reshape(-1,3)
            directions = finite_float32(directions,'Ray directions').reshape(-1,3)
            rays = ray_tensor(origins,directions)
            scene = resolve_scene(geometry, scenes)
            def convert(a):
                return a if self.output_numpy else a.tolist()
            if self.outputs[0].is_linked and not any(s.is_linked for s in list(self.outputs)[1:]):
                outputs[0].append(convert(scene.count_intersections(rays).numpy()))
                for out in outputs[1:]:
                    out.append([])
                continue
            result = scene.list_intersections(rays)
            row = format_intersections(result,origins,directions,self.output_numpy)
            for out, value in zip(outputs, row):
                out.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3MeshRaycastAllNode,))
