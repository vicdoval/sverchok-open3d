"""Read Blender native PointCloud objects into Open3D without mesh conversion."""
import bpy
import numpy as np
from bpy.props import BoolProperty, StringProperty, EnumProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok_open3d.dependencies import open3d as o3d


def read_attribute(data,name,types,field,width):
    attr = data.attributes.get(name)
    if attr is None:
        return None
    if attr.domain != 'POINT' or attr.data_type not in types:
        raise ValueError(f'Attribute {name!r} has incompatible domain or data type')
    array = np.empty((len(data.points),width),dtype=np.float32)
    attr.data.foreach_get(field,array.ravel())
    if not np.isfinite(array).all():
        raise ValueError(f'Attribute {name!r} contains nonfinite values')
    return array


def read_cloud(obj,world=False,depsgraph=None,color_name='Color',normal_name='normal_o3d'):
    if obj is None or obj.type != 'POINTCLOUD':
        raise TypeError('Expected a native Blender PointCloud object')
    source = obj.evaluated_get(depsgraph) if depsgraph is not None else obj
    data = source.data
    matrix = source.matrix_world.copy()
    positions = read_attribute(data,'position',('FLOAT_VECTOR',),'vector',3)
    if positions is None:
        if len(data.points):
            raise ValueError('PointCloud position attribute is missing')
        positions = np.empty((0,3),dtype=np.float32)
    colors = read_attribute(data,color_name,('FLOAT_COLOR','BYTE_COLOR'),'color',4) if color_name else None
    normals = read_attribute(data,normal_name,('FLOAT_VECTOR',),'vector',3) if normal_name else None
    radius = read_attribute(data,'radius',('FLOAT',),'value',1)
    positions = positions.astype(np.float64)
    if world:
        transform = np.asarray(matrix,dtype=np.float64)
        positions = positions @ transform[:3,:3].T + transform[:3,3]
        if normals is not None:
            try:
                normals = normals.astype(np.float64) @ np.linalg.inv(transform[:3,:3])
            except np.linalg.LinAlgError as exc:
                raise ValueError('Cannot transform normals with a singular object matrix') from exc
            lengths = np.linalg.norm(normals,axis=1)
            np.divide(normals,lengths[:,None],out=normals,where=lengths[:,None]>0)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(positions))
    if colors is not None:
        cloud.colors = o3d.utility.Vector3dVector(colors[:,:3].astype(np.float64))
    if normals is not None:
        cloud.normals = o3d.utility.Vector3dVector(normals.astype(np.float64))
    radii = radius[:,0] if radius is not None else np.empty(0,dtype=np.float32)
    return cloud,radii,matrix


class SvO3PointCloudObjectInNode(bpy.types.Node,SverchCustomTreeNode):
    """Import native Blender PointCloud data into an Open3D point cloud."""
    bl_idname = 'SvO3PointCloudObjectInNode'
    bl_label = 'Point Cloud Object In'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    coordinates: EnumProperty(items=[
        ('LOCAL','Local','Keep object-space coordinates'),
        ('WORLD','World','Apply the world transform')],default='LOCAL',update=updateNode)
    evaluated: BoolProperty(name='Evaluated',default=False,update=updateNode)
    color_name: StringProperty(name='Color Attribute',default='Color',update=updateNode)
    normal_name: StringProperty(name='Normal Attribute',default='normal_o3d',update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvObjectSocket','Objects').object_kinds = 'POINTCLOUD'
        self.outputs.new('SvO3PointCloudSocket','O3D Point Cloud')
        self.outputs.new('SvStringsSocket','Radius')
        self.outputs.new('SvMatrixSocket','Matrix')

    def draw_buttons(self,context,layout):
        layout.prop(self,'coordinates',expand=True)
        layout.prop(self,'evaluated')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'color_name')
        layout.prop(self,'normal_name')
        layout.prop(self,'output_numpy')

    def process_objects(self,objects,depsgraph=None):
        clouds,radii,matrices = [],[],[]
        for obj in objects:
            cloud,radius,matrix = read_cloud(obj,self.coordinates=='WORLD',depsgraph,
                self.color_name,self.normal_name)
            clouds.append(cloud)
            radii.append(radius if self.output_numpy else radius.tolist())
            matrices.append(matrix)
        return clouds,radii,matrices

    def process(self):
        if not any(s.is_linked for s in self.outputs):
            return
        socket = self.inputs[0]
        if socket.is_linked:
            objects = socket.sv_get(deepcopy=False,default=[])
        else:
            obj = socket.object_ref_pointer
            objects = [obj] if obj is not None else []
        depsgraph = bpy.context.evaluated_depsgraph_get() if self.evaluated else None
        for s,value in zip(self.outputs,self.process_objects(objects,depsgraph)):
            if s.is_linked:
                s.sv_set(value)

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudObjectInNode,))
