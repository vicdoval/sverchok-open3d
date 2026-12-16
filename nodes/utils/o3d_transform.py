
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty
from mathutils import Matrix
import copy
import sverchok
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, numpy_full_list_cycle, changable_sockets, get_other_socket
from sverchok.utils.field.scalar import SvScalarField
from sverchok.utils.field.vector import SvVectorField
from sverchok.utils.sv_logging import sv_logger
from sverchok.utils.modules.matrix_utils import matrix_apply_np
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

import numpy as np
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import calc_normals

transformation_dict = {
'SvVerticesSocket': 'VECTOR',
'SvMatrixSocket': 'MATRIX',
'SvStringsSocket': 'NUMBER',
'SvVectorFieldSocket': 'VECTOR_FIELD',
'SvScalarFieldSocket': 'SCALAR_FIELD'
}
def transform_mode(transformation):
    if isinstance(transformation[0], Matrix):
        transformation_mode = 'MATRIX'
    elif isinstance(transformation[0], SvScalarField):
        transformation_mode = 'SCALAR_FIELD'
    elif isinstance(transformation[0], SvVectorField):
        transformation_mode = 'VECTOR_FIELD'
    elif isinstance(transformation[0], np.ndarray):
        if transformation[0].shape[1] == 3:
            transformation_mode = 'VECTOR'
        else:
            transformation_mode = 'NUMBER'
    elif isinstance(transformation[0], (list, tuple)):
        if isinstance(transformation[0][0], (list, tuple)) and len(transformation[0][0]) == 3:
            transformation_mode = 'VECTOR'
        else:
            transformation_mode = 'NUMBER'
    else:
        raise Exception('Not Valid Transformation')

    return transformation_mode

def vector_transform(af_verts, transformation, transformation_mode, iterations, coeff):
    if transformation_mode == 'MATRIX':
        matrix = np.asarray(transformation,dtype=np.float64)
        if matrix.shape != (4,4) or not np.isfinite(matrix).all():
            raise ValueError('Transformation matrix must be finite and 4x4')
        for i in range(iterations):
            af_verts += (af_verts @ matrix[:3,:3].T + matrix[:3,3] - af_verts)*coeff[i%len(coeff)]
    elif transformation_mode == 'VECTOR':
        offset_verts = numpy_full_list_cycle(np.array(transformation), af_verts.shape[0])
        for i in range(iterations):
            af_verts += offset_verts * coeff[i%len(coeff)]
    elif transformation_mode == 'VECTOR_FIELD':
        for i in range(iterations):
            i_coeff = coeff[i%len(coeff)]
            xs, ys, zs = transformation.evaluate_grid(af_verts[:, 0], af_verts[:, 1], af_verts[:, 2])
            af_verts[:, 0] += xs * i_coeff
            af_verts[:, 1] += ys * i_coeff
            af_verts[:, 2] += zs * i_coeff

    return af_verts


def number_transform(tris, transformation, verts, np_mask, use_mask, iterations, coeff):
    if len(transformation) == len(verts) and use_mask:
        offset_vals = (np.array(transformation)[np_mask])[:, np.newaxis]
    else:
        if use_mask:
            offset_vals = numpy_full_list_cycle(np.array(transformation), verts[np_mask].shape[0])[:, np.newaxis]
        else:
            offset_vals = numpy_full_list_cycle(np.array(transformation), verts.shape[0])[:, np.newaxis]


    for i in range(iterations):
        _, v_normals = calc_normals([verts, tris], v_normals=True, output_numpy=True, as_array=True)
        if use_mask:
            verts[np_mask] += v_normals[np_mask] * offset_vals * coeff[i%len(coeff)]
        else:
            verts += v_normals * offset_vals * coeff[i%len(coeff)]
    return verts

def scalar_field_transform(tris, transformation, verts, np_mask, use_mask, iterations, coeff):
    for i in range(iterations):
        _, v_normals = calc_normals([verts, tris], v_normals=True, output_numpy=True, as_array=True)
        if use_mask:
            offset_vals = transformation.evaluate_grid(verts[np_mask, 0], verts[np_mask, 1], verts[np_mask, 2])
            verts[np_mask] += v_normals[np_mask] * offset_vals[:, np.newaxis] * coeff[i%len(coeff)]
        else:
            offset_vals = transformation.evaluate_grid(verts[:, 0], verts[:, 1], verts[:, 2])
            verts += v_normals * offset_vals[:, np.newaxis] * coeff[i%len(coeff)]
    return verts

def update_point_attributes(result, original, mode, transformation, iterations, coeff, full_selection):
    """Update attributes for known affine maps, invalidate for arbitrary deformation."""
    if not (result.has_normals() or result.has_covariances()):
        return
    linear = None
    if full_selection and mode == 'MATRIX':
        matrix = np.asarray(transformation,dtype=np.float64)
        linear = np.eye(3)
        for i in range(iterations):
            linear = (np.eye(3) + coeff[i%len(coeff)]*(matrix[:3,:3]-np.eye(3))) @ linear
    elif full_selection and mode == 'VECTOR':
        vectors = np.asarray(transformation,dtype=np.float64).reshape(-1,3)
        if len(vectors) and np.all(vectors == vectors[0]):
            return
    if linear is None or not np.isfinite(linear).all():
        result.normals = o3d.utility.Vector3dVector()
        result.covariances = o3d.utility.Matrix3dVector()
        return
    if np.array_equal(linear,np.eye(3)):
        return
    if result.has_normals():
        try:
            inverse = np.linalg.inv(linear)
        except np.linalg.LinAlgError:
            result.normals = o3d.utility.Vector3dVector()
        else:
            normals = np.asarray(original.normals) @ inverse
            lengths = np.linalg.norm(normals,axis=1,keepdims=True)
            np.divide(normals,lengths,out=normals,where=lengths>0)
            if np.isfinite(normals).all():
                result.normals = o3d.utility.Vector3dVector(normals)
            else:
                result.normals = o3d.utility.Vector3dVector()
    if result.has_covariances():
        covariances = linear @ np.asarray(original.covariances) @ linear.T
        result.covariances = (o3d.utility.Matrix3dVector(covariances) if np.isfinite(covariances).all()
                              else o3d.utility.Matrix3dVector())


class SvO3Transform(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Open 3D Geometry Transform
    Tooltip: Apply Matrixes, Vector Fields and Scalar Fields to Open 3d Geometry
    """
    bl_idname = 'SvO3Transform'
    bl_label = 'Open3d Transform'
    bl_icon = 'MESH_DATA'
    sv_icon = 'SV_O3_OPEN3D_LOGO'
    sv_dependencies = ['open3d']
    
    methods = [
        ('VECTOR', "VECTOR", "", 0),
        ('MATRIX', "MATRIX", "", 1),
        ('NUMBER', "NUMBER", "", 2),
        ('VECTOR_FIELD', "VECTOR_FIELD", "", 3),
        ('SCALAR_FIELD', "SCALAR_FIELD", "", 4),
    ]

    method: EnumProperty(
        name="Method",
        items=methods,
        default='MATRIX')
    iterations: IntProperty(
        name="Iterations",
        default=1,
        update=updateNode)
    coefficient: FloatProperty(
        name="Coefficient",
        default=1,
        update=updateNode)

    def sv_init(self, context):
        self.width = 200
        geom = self.inputs.new('SvStringsSocket', "O3D Geometry")
        geom.is_mandatory = True
        geom.nesting_level = 1
        transf = self.inputs.new('SvStringsSocket', "Transformation")
        transf.is_mandatory = True
        transf.nesting_level = 1
        mask = self.inputs.new('SvStringsSocket', "Mask")
        mask.nesting_level = 2
        iterations = self.inputs.new('SvStringsSocket', "Iterations")
        iterations.prop_name = 'iterations'
        iterations.nesting_level = 1
        iterations.default_mode = 'EMPTY_LIST'
        iterations.pre_processing = 'ONE_ITEM'
        coeff = self.inputs.new('SvStringsSocket', "Coefficient")
        coeff.prop_name = 'coefficient'
        coeff.nesting_level = 2

        self.outputs.new('SvStringsSocket', "O3D Geometry")

    def sv_update(self):
        '''adapt socket type to input type'''
        if 'O3D Geometry' in self.inputs and self.inputs['O3D Geometry'].links:
            inputsocketname = 'O3D Geometry'
            outputsocketname = ['O3D Geometry']
            changable_sockets(self, inputsocketname, outputsocketname)
            if self.outputs['O3D Geometry'].bl_idname == 'SvO3TriangleMeshSocket':
                self.outputs['O3D Geometry'].label = 'O3D Triangle Mesh'
            else:
                self.outputs['O3D Geometry'].label = 'O3D Point Cloud'
            in_socket = self.inputs['Transformation']
            if in_socket.is_linked:
                in_other = get_other_socket(in_socket)
                if in_other:
                    s_type = in_other.bl_idname
                    self.method = transformation_dict[s_type]
    def pre_setup(self):
        if self.method == 'NUMBER':
            self.inputs['Transformation'].nesting_level = 2
        elif self.method == 'VECTOR':
            self.inputs['Transformation'].nesting_level = 3
        else:
            self.inputs['Transformation'].nesting_level = 1

    def process_data(self, params):
        mesh_out = []
        transformation_mode = self.method
        for mesh, transformation, mask, iterations, coeff in zip(*params):
            if isinstance(mesh,o3d.geometry.TriangleMesh):
                geo_type = 'TRIS'
            elif isinstance(mesh,o3d.geometry.PointCloud):
                geo_type = 'POINT_CLOUD'
            else:
                raise TypeError(f"Unsupported Open3D geometry type: {type(mesh)}")
            new_mesh = copy.deepcopy(mesh)
            verts = np.asarray(new_mesh.vertices if geo_type == 'TRIS' else new_mesh.points)
            iterations = int(iterations)
            if not len(verts) or iterations <= 0:
                mesh_out.append(new_mesh)
                continue
            if not len(coeff) or not np.isfinite(coeff).all():
                raise ValueError('Coefficient must contain finite values')
            use_mask = len(mask) > 0
            if use_mask:
                np_mask = numpy_full_list_cycle(np.array(mask).astype('bool'),len(verts))
                if not np.any(np_mask):
                    mesh_out.append(new_mesh)
                    continue
                af_verts = verts[np_mask]
            else:
                np_mask = []
                af_verts = verts
            if transformation_mode in ['MATRIX','VECTOR','VECTOR_FIELD']:
                if transformation_mode == 'VECTOR' and not len(transformation):
                    raise ValueError('Vector transformation must not be empty')
                vector_transform(af_verts,transformation,transformation_mode,iterations,coeff)
                if use_mask:
                    verts[np_mask] = af_verts
            elif geo_type == 'TRIS':
                tris = np.asarray(mesh.triangles)
                if transformation_mode == 'NUMBER':
                    if not len(transformation):
                        raise ValueError('Number transformation must not be empty')
                    number_transform(tris,transformation,verts,np_mask,use_mask,iterations,coeff)
                else:
                    scalar_field_transform(tris,transformation,verts,np_mask,use_mask,iterations,coeff)
            else:
                raise ValueError('Transformation along normal is not implemented for Point Clouds')
            if not np.isfinite(verts).all():
                raise ValueError('Transformed coordinates must be finite')
            original = np.asarray(mesh.vertices if geo_type == 'TRIS' else mesh.points)
            # NumPy views already write into the independent Open3D copy.
            # Do not allocate a second coordinate buffer.
            if not np.array_equal(verts,original):
                if geo_type == 'TRIS':
                    if mesh.has_vertex_normals():
                        new_mesh.compute_vertex_normals()
                        if not mesh.has_triangle_normals():
                            new_mesh.triangle_normals = o3d.utility.Vector3dVector()
                    elif mesh.has_triangle_normals():
                        new_mesh.compute_triangle_normals()
                else:
                    update_point_attributes(new_mesh,mesh,transformation_mode,transformation,
                                            iterations,coeff,not use_mask or np.all(np_mask))
            mesh_out.append(new_mesh)
        return mesh_out



def register():
    bpy.utils.register_class(SvO3Transform)

def unregister():
    bpy.utils.unregister_class(SvO3Transform)
