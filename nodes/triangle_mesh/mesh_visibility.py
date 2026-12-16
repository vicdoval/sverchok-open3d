"""Finite-segment visibility using a shared raycasting scene."""
import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, list_match_func
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .mesh_spatial_query import resolve_scene, update_geometry_input
from sverchok_open3d.utils.spatial_validation import ray_tensor


class SvO3MeshVisibilityNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Check whether finite segments are blocked by a triangle surface."""
    bl_idname = 'SvO3MeshVisibilityNode'
    bl_label = 'Triangle Mesh Visibility'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry',items=[
        ('MESH','Mesh','Build a scene from a mesh'),
        ('SCENE','Scene','Reuse a prebuilt scene')],
        default='MESH',update=update_geometry_input)
    epsilon: FloatProperty(name='Endpoint Tolerance',default=1e-5,min=0,
        precision=6,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Origins').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Targets').is_mandatory = True
        for kind,name in [('SvStringsSocket','Visible'),
                          ('SvVerticesSocket','Blocker Position'),
                          ('SvStringsSocket','Blocker Distance'),
                          ('SvStringsSocket','Mesh Index'),
                          ('SvStringsSocket','Face Index')]:
            self.outputs.new(kind,name)

    def draw_buttons(self, context, layout):
        layout.prop(self,'geometry_mode',expand=True)
        layout.prop(self,'epsilon')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(5)]
        scenes = {}
        eps = self.epsilon
        for geometry, origins, targets in zip(*params):
            if not len(origins) or not len(targets):
                for out in outputs:
                    out.append([])
                continue
            origins, targets = list_match_func[self.list_match]([origins,targets])
            origins = np.asarray(origins,dtype=np.float64).reshape(-1,3)
            targets = np.asarray(targets,dtype=np.float64).reshape(-1,3)
            delta = targets-origins
            length = np.linalg.norm(delta,axis=1)
            if not np.isfinite(origins).all() or not np.isfinite(targets).all() or not np.isfinite(length).all():
                raise ValueError('Segment coordinates must be finite')
            visible = np.ones(len(origins),dtype=bool)
            positions = np.full((len(origins),3),np.nan)
            distances = np.full(len(origins),np.inf)
            meshes = np.full(len(origins),-1,dtype=np.int64)
            faces = meshes.copy()
            active = np.flatnonzero(length > 2*eps)
            if len(active):
                scene = resolve_scene(geometry,scenes)
                direction = delta[active]/length[active,None]
                start = origins[active]+eps*direction
                rays = ray_tensor(start,direction)
                hits = scene.cast_rays(rays)
                t = hits['t_hit'].numpy().astype(np.float64)+eps
                blocked = np.isfinite(t) & (t < length[active]-eps)
                ids = active[blocked]
                visible[ids] = False
                positions[ids] = origins[ids]+t[blocked,None]*direction[blocked]
                distances[ids] = t[blocked]
                meshes[ids] = hits['geometry_ids'].numpy()[blocked]
                faces[ids] = hits['primitive_ids'].numpy()[blocked]
            for out,value in zip(outputs,[visible,positions,distances,meshes,faces]):
                out.append(value if self.output_numpy else value.tolist())
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3MeshVisibilityNode,))
