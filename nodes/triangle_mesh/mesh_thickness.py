"""Directional thickness from exterior rays through closed triangle meshes."""
import bpy
import numpy as np
from bpy.props import EnumProperty, BoolProperty, FloatProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, list_match_func
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .mesh_spatial_query import resolve_scene, update_geometry_input
from sverchok_open3d.utils.spatial_validation import ray_tensor


def measure_thickness(scene, origins, directions, epsilon):
    origins = np.asarray(origins, dtype=np.float64).reshape(-1,3)
    directions = np.asarray(directions, dtype=np.float64).reshape(-1,3)
    lengths = np.linalg.norm(directions,axis=1)
    if not np.isfinite(origins).all() or not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError('Rays require finite origins and nonzero finite directions')
    unit = directions / lengths[:,None]
    rays = ray_tensor(origins,unit)
    result = scene.list_intersections(rays)
    return format_thickness(result,origins,unit,epsilon)


def format_thickness(result, origins, unit, epsilon):
    """Select the first distinct pair on the first hit mesh in one batch."""
    splits = result['ray_splits'].numpy().astype(np.int64)
    t = result['t_hit'].numpy()
    geom = result['geometry_ids'].numpy()
    faces = result['primitive_ids'].numpy()
    n = len(origins)
    valid = np.zeros(n,dtype=bool)
    thickness = np.full(n,np.nan)
    entry = np.full((n,3),np.nan)
    exit = entry.copy()
    mesh_ids = np.full(n,-1,dtype=np.int64)
    entry_faces = mesh_ids.copy()
    exit_faces = mesh_ids.copy()
    counts = np.diff(splits)
    ray_ids = np.repeat(np.arange(n,dtype=np.int64),counts)
    eligible = np.flatnonzero(np.isfinite(t) & (t > epsilon))
    if len(eligible):
        order = eligible[np.lexsort((t[eligible],ray_ids[eligible]))]
        sorted_rays = ray_ids[order]
        first_mask = np.empty(len(order),dtype=bool)
        first_mask[0] = True
        first_mask[1:] = sorted_rays[1:] != sorted_rays[:-1]
        first = order[first_mask]
        first_for_ray = np.full(n,-1,dtype=np.int64)
        first_for_ray[ray_ids[first]] = first
        first_hit = first_for_ray[sorted_rays]
        candidates = order[(geom[order]==geom[first_hit]) & (t[order]>t[first_hit]+epsilon)]
        if len(candidates):
            candidate_rays = ray_ids[candidates]
            take = np.empty(len(candidates),dtype=bool)
            take[0] = True
            take[1:] = candidate_rays[1:] != candidate_rays[:-1]
            second = candidates[take]
            ids = ray_ids[second]
            first = first_for_ray[ids]
            a,b = t[first].astype(np.float64),t[second].astype(np.float64)
            valid[ids] = True
            thickness[ids] = b-a
            entry[ids] = origins[ids]+a[:,None]*unit[ids]
            exit[ids] = origins[ids]+b[:,None]*unit[ids]
            mesh_ids[ids] = geom[first]
            entry_faces[ids] = faces[first]
            exit_faces[ids] = faces[second]
    return valid,thickness,entry,exit,mesh_ids,entry_faces,exit_faces



class SvO3MeshThicknessNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """First chord through the first hit mesh, assuming exterior ray origins."""
    bl_idname = 'SvO3MeshThicknessNode'
    bl_label = 'Triangle Mesh Thickness'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry',items=[
        ('MESH','Mesh','Build a scene from a mesh'),
        ('SCENE','Scene','Reuse a prebuilt scene')],
        default='MESH',update=update_geometry_input)
    epsilon: FloatProperty(name='Hit Tolerance',default=1e-6,min=0,
        precision=6,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Origins').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Directions').is_mandatory = True
        for kind,name in [('SvStringsSocket','Valid'),('SvStringsSocket','Thickness'),
                          ('SvVerticesSocket','Entry'),('SvVerticesSocket','Exit'),
                          ('SvStringsSocket','Mesh Index'),('SvStringsSocket','Entry Face'),
                          ('SvStringsSocket','Exit Face')]:
            self.outputs.new(kind,name)

    def draw_buttons(self,context,layout):
        layout.prop(self,'geometry_mode',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'epsilon')
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        outputs = [[] for _ in range(7)]
        scenes = {}
        for geometry,origins,directions in zip(*params):
            if not len(origins) or not len(directions):
                for out in outputs:
                    out.append([])
                continue
            origins,directions = list_match_func[self.list_match]([origins,directions])
            row = measure_thickness(resolve_scene(geometry,scenes),origins,directions,self.epsilon)
            for out,value in zip(outputs,row):
                out.append(value if self.output_numpy else value.tolist())
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3MeshThicknessNode,))
