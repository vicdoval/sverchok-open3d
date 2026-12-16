
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty
from mathutils import Matrix
import copy
import sverchok
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, fullList
from sverchok.utils.sv_logging import sv_logger
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import triangle_mesh_viewer_map

def extract_components(mesh, labels, counts, face_ids=None):
    """Build compact component meshes without copying the entire source per part."""
    if not len(counts):
        return []
    vertices = np.asarray(mesh.vertices)
    triangles = np.asarray(mesh.triangles)
    order = np.argsort(labels, kind='stable')
    if face_ids is not None:
        order = np.asarray(face_ids, dtype=np.int64)[order]
    boundaries = np.concatenate(([0], np.cumsum(counts,dtype=np.int64)))
    vertex_attrs = [(name,np.asarray(getattr(mesh,name))) for name,present in
                    (('vertex_normals',mesh.has_vertex_normals()),
                     ('vertex_colors',mesh.has_vertex_colors())) if present]
    normals = np.asarray(mesh.triangle_normals) if mesh.has_triangle_normals() else None
    uvs = np.asarray(mesh.triangle_uvs).reshape(-1,3,2) if mesh.has_triangle_uvs() else None
    material_ids = np.asarray(mesh.triangle_material_ids) if mesh.has_triangle_material_ids() else None
    textures = mesh.textures
    result = []
    for start,end in zip(boundaries[:-1],boundaries[1:]):
        face_ids = order[start:end]
        vertex_ids, inverse = np.unique(triangles[face_ids],return_inverse=True)
        part = o3d.geometry.TriangleMesh(
            o3d.utility.Vector3dVector(vertices[vertex_ids]),
            o3d.utility.Vector3iVector(inverse.reshape(-1,3).astype(np.int32)))
        for name,values in vertex_attrs:
            setattr(part,name,o3d.utility.Vector3dVector(values[vertex_ids]))
        if normals is not None:
            part.triangle_normals = o3d.utility.Vector3dVector(normals[face_ids])
        if uvs is not None:
            part.triangle_uvs = o3d.utility.Vector2dVector(uvs[face_ids].reshape(-1,2))
        if material_ids is not None:
            part.triangle_material_ids = o3d.utility.IntVector(material_ids[face_ids].astype(np.int32,copy=False))
        if textures:
            part.textures = textures
        result.append(part)
    return result


class SvO3TriangleMeshSeparateNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Separate Loose Parts
    Tooltip: Open3d Triangle Mesh Separate Loose Parts
    """
    bl_idname = 'SvO3TriangleMeshSeparateNode'
    bl_label = 'Triangle Mesh Separate Loose'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    
    viewer_map = triangle_mesh_viewer_map
    join: BoolProperty(
        name='Flat List',
        description='Flatten all meshes to a single list of meshes',
        default=True,
        update=updateNode
    )
    def sv_init(self, context):
        self.width = 200
        self.inputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh").is_mandatory = True

        self.outputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")
        self.outputs.new('SvStringsSocket', "Num of Triangles")
        self.outputs.new('SvStringsSocket', "Area")
        self.outputs.new('SvStringsSocket', 'Component IDs')
        self.outputs.new('SvStringsSocket', 'Source Face Indices')


    def draw_buttons(self, context, layout):
        layout.prop(self, 'join')


    def process_data(self, params):

        mesh_out, area_out, number_out, labels_out, face_ids_out = [], [], [], [], []
        offset = 0
        for mesh in params[0]:
            meshes = []
            indexes, number, area = mesh.cluster_connected_triangles()
            labels = np.asarray(indexes,dtype=np.int64)
            counts = np.asarray(number,dtype=np.int64)
            labels_out.append((labels + offset if self.join else labels).tolist())
            # Stable grouping in O(F log F), never scan all faces once per component.
            order = np.argsort(labels, kind='stable')
            groups = np.split(order,np.cumsum(counts)[:-1]) if len(counts) else []
            if self.join:
                face_ids_out.extend(group.tolist() for group in groups)
                offset += len(counts)
            else:
                face_ids_out.append([group.tolist() for group in groups])
            if self.join:
                area_out.extend(np.asarray(area).tolist())
                number_out.extend(np.asarray(number).tolist())
            else:
                area_out.append(np.asarray(area).tolist())
                number_out.append(np.asarray(number).tolist())
            # Skip extraction when only the component statistics are connected.
            stats_only = not self.outputs[0].is_linked and any(s.is_linked for s in self.outputs[1:])
            if not stats_only:
                meshes = extract_components(mesh,np.asarray(indexes),np.asarray(number))
            if self.join:
                mesh_out.extend(meshes)
            else:
                mesh_out.append(meshes)

        if self.join:
            return mesh_out, [number_out], [area_out], labels_out, face_ids_out

        return mesh_out, number_out, area_out, labels_out, face_ids_out



def register():
    bpy.utils.register_class(SvO3TriangleMeshSeparateNode)

def unregister():
    bpy.utils.unregister_class(SvO3TriangleMeshSeparateNode)
