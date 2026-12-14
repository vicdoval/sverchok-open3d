"""Persistent native Blender mesh objects from Open3D triangle meshes."""
import uuid
import bpy
import numpy as np
from bpy.props import BoolProperty, StringProperty, PointerProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok_open3d.dependencies import open3d as o3d

OWNER = 'sv_o3d_triangle_mesh_owner'
SLOT = 'sv_o3d_triangle_mesh_slot'


def flatten_meshes(data):
    if isinstance(data,o3d.geometry.TriangleMesh):
        yield data
    elif isinstance(data,(list,tuple)):
        for item in data:
            yield from flatten_meshes(item)
    else:
        raise TypeError('Expected Open3D TriangleMesh data')


def mesh_arrays(source):
    vertices = np.asarray(source.vertices,dtype=np.float32)
    triangles = np.asarray(source.triangles,dtype=np.int32)
    if not np.isfinite(vertices).all():
        raise ValueError('Mesh coordinates must be finite Float32 values')
    if triangles.size and (triangles.min()<0 or triangles.max()>=len(vertices)):
        raise ValueError('Triangle indices out of bounds')
    if np.any((triangles[:,0]==triangles[:,1]) | (triangles[:,1]==triangles[:,2]) | (triangles[:,2]==triangles[:,0])):
        raise ValueError('Triangles must reference three distinct vertices')
    return vertices,triangles


def same_topology(data,vertices,triangles):
    if len(data.vertices)!=len(vertices) or len(data.polygons)!=len(triangles) or len(data.loops)!=3*len(triangles):
        return False
    if not len(triangles):
        return True
    sizes = np.empty(len(triangles),dtype=np.int32)
    data.polygons.foreach_get('loop_total',sizes)
    if not np.all(sizes==3):
        return False
    existing = np.empty(triangles.size,dtype=np.int32)
    data.loops.foreach_get('vertex_index',existing)
    return np.array_equal(existing,triangles.ravel())


def write_attributes(data,source,smooth,material):
    color = data.color_attributes.get('Color')
    if source.has_vertex_colors():
        values = np.ones((len(data.vertices),4),dtype=np.float32)
        values[:,:3] = np.asarray(source.vertex_colors)
        if color is None:
            color = data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
        color.data.foreach_set('color',values.ravel())
    elif color is not None:
        data.color_attributes.remove(color)
    uv = data.uv_layers.get('UVMap')
    if source.has_triangle_uvs():
        if uv is None:
            uv = data.uv_layers.new(name='UVMap',do_init=False)
        uv.uv.foreach_set('vector',np.asarray(source.triangle_uvs,dtype=np.float32).ravel())
    elif uv is not None:
        data.uv_layers.remove(uv)
    for name,present,values,domain in (
        ('normal_o3d',source.has_vertex_normals(),source.vertex_normals,'POINT'),
        ('face_normal_o3d',source.has_triangle_normals(),source.triangle_normals,'FACE')):
        attr = data.attributes.get(name)
        if present:
            if attr is None:
                attr = data.attributes.new(name,'FLOAT_VECTOR',domain)
            attr.data.foreach_set('vector',np.asarray(values,dtype=np.float32).ravel())
        elif attr is not None:
            data.attributes.remove(attr)
    data.polygons.foreach_set('use_smooth',np.full(len(data.polygons),smooth,dtype=bool))
    if material is not None:
        if len(data.materials):
            data.materials[0] = material
        else:
            data.materials.append(material)
    if source.has_triangle_material_ids():
        # Keep the original Open3D IDs even if no corresponding Blender slots exist.
        ids = np.asarray(source.triangle_material_ids,dtype=np.int32)
        attr = data.attributes.get('material_id_o3d')
        if attr is None:
            attr = data.attributes.new('material_id_o3d','INT','FACE')
        attr.data.foreach_set('value',ids)
        indices = np.where((ids>=0)&(ids<len(data.materials)),ids,0).astype(np.int32)
    else:
        attr = data.attributes.get('material_id_o3d')
        if attr is not None:
            data.attributes.remove(attr)
        indices = np.zeros(len(data.polygons),dtype=np.int32)
    data.polygons.foreach_set('material_index',indices)


def write_mesh(obj,source,owner,smooth=False,material=None):
    vertices,triangles = mesh_arrays(source)
    # Validate attribute values before writing to an existing datablock.
    for present,values in ((source.has_vertex_colors(),source.vertex_colors),
                           (source.has_triangle_uvs(),source.triangle_uvs),
                           (source.has_vertex_normals(),source.vertex_normals),
                           (source.has_triangle_normals(),source.triangle_normals)):
        if present and not np.isfinite(np.asarray(values,dtype=np.float32)).all():
            raise ValueError('Mesh attributes must be finite Float32 values')
    old = obj.data
    reuse = old.users==1 and old.get(OWNER)==owner and same_topology(old,vertices,triangles)
    data = old if reuse else bpy.data.meshes.new(obj.name)
    try:
        if not reuse:
            data[OWNER] = owner
            for mat in old.materials:
                data.materials.append(mat)
            data.vertices.add(len(vertices))
            data.loops.add(3*len(triangles))
            data.polygons.add(len(triangles))
            data.loops.foreach_set('vertex_index',triangles.ravel())
            data.polygons.foreach_set('loop_start',np.arange(0,triangles.size,3,dtype=np.int32))
            data.polygons.foreach_set('loop_total',np.full(len(triangles),3,dtype=np.int32))
        data.vertices.foreach_set('co',vertices.ravel())
        data.update(calc_edges=not reuse)
        write_attributes(data,source,smooth,material)
        data.update()
    except Exception:
        if not reuse:
            bpy.data.meshes.remove(data)
        raise
    if not reuse:
        obj.data = data
        if old.users==0 and old.get(OWNER)==owner:
            bpy.data.meshes.remove(old)


from sverchok_open3d.utils.viewer_conventions import viewer_color, new_object_name, slot_name, detach_objects


class SvO3TriangleMeshObjectViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Create and update native Blender mesh objects directly from Open3D."""
    bl_idname = 'SvO3TriangleMeshObjectViewerNode'
    bl_label = 'Triangle Mesh Object Viewer'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    owner: StringProperty(default='',options={'HIDDEN'})
    object_name: StringProperty(name='Name',default='Open3D Mesh',update=updateNode)
    activate: BoolProperty(name='Active',default=True,update=updateNode)
    smooth: BoolProperty(name='Smooth Shading',default=False,update=updateNode)
    collection: PointerProperty(name='Collection',type=bpy.types.Collection,update=updateNode)
    material: PointerProperty(name='Material',type=bpy.types.Material,update=updateNode)

    @property
    def sv_default_color(self):
        return viewer_color()

    def sv_init(self,context):
        self.owner = uuid.uuid4().hex
        self.object_name = new_object_name()
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh')
        self.outputs.new('SvObjectSocket','Objects')

    def sv_copy(self,node):
        self.owner = uuid.uuid4().hex
        self.object_name = new_object_name()

    def owned_objects(self):
        return [o for o in bpy.data.objects if self.owner and o.type=='MESH' and o.get(OWNER)==self.owner]

    def remove_object(self,obj):
        data = obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        if data.users==0 and data.get(OWNER)==self.owner:
            bpy.data.meshes.remove(data)

    def sv_free(self):
        detach_objects(self.owned_objects(),OWNER,SLOT,self.owner)

    def show_viewport(self,is_show):
        for obj in self.owned_objects():
            obj.hide_viewport = not (is_show and self.activate)

    def draw_buttons(self,context,layout):
        layout.prop(self,'activate',toggle=True)
        layout.prop(self,'object_name')
        layout.prop(self,'smooth')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'collection')
        layout.prop(self,'material')

    def sync_meshes(self,meshes,context):
        if not self.owner:
            self.owner = uuid.uuid4().hex
        previous = {}
        for obj in self.owned_objects():
            previous.setdefault(obj.get(SLOT),[]).append(obj)
        result = []
        collection = self.collection or context.scene.collection
        for i,source in enumerate(meshes):
            candidates = previous.get(i,[])
            created = not candidates
            if candidates:
                obj = candidates.pop(0)
            else:
                data = bpy.data.meshes.new(self.object_name)
                data[OWNER] = self.owner
                obj = bpy.data.objects.new(self.object_name,data)
                obj[OWNER] = self.owner
                obj[SLOT] = i
            try:
                write_mesh(obj,source,self.owner,self.smooth,self.material)
                if obj.name not in collection.objects:
                    collection.objects.link(obj)
                desired = slot_name(self.object_name,i)
                if obj.name != desired:
                    obj.name = desired
                obj.hide_viewport = not self.id_data.sv_show
            except Exception:
                if created:
                    self.remove_object(obj)
                raise
            result.append(obj)
        for candidates in previous.values():
            for obj in candidates:
                self.remove_object(obj)
        return result

    def process(self):
        if not self.activate:
            self.show_viewport(False)
            if self.outputs[0].is_linked:
                self.outputs[0].sv_set(sorted(self.owned_objects(),key=lambda o:o.get(SLOT)))
            return
        data = self.inputs[0].sv_get(deepcopy=False,default=[])
        objects = self.sync_meshes(flatten_meshes(data),bpy.context)
        if self.outputs[0].is_linked:
            self.outputs[0].sv_set(objects)

register, unregister = bpy.utils.register_classes_factory((SvO3TriangleMeshObjectViewerNode,))
