"""Persistent native Blender PointCloud objects from Open3D clouds."""
import uuid
import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, StringProperty, PointerProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.point_cloud_viewer import attribute_group, match_values, rgba

OWNER = 'sv_o3d_pointcloud_owner'
SLOT = 'sv_o3d_pointcloud_slot'


def flatten_clouds(data):
    if isinstance(data,o3d.geometry.PointCloud):
        yield data
    elif isinstance(data,(list,tuple)):
        for item in data:
            yield from flatten_clouds(item)
    else:
        raise TypeError('Expected Open3D PointCloud data')


def remove_owned_data(data, owner):
    if data and data.users == 0 and data.get(OWNER) == owner:
        bpy.data.pointclouds.remove(data)


def allocate_points(obj, count, owner, context):
    """Use a temporary Points GN modifier to allocate native point storage."""
    old = obj.data
    if len(old.points) == count and old.users == 1 and old.get(OWNER) == owner:
        return
    if count == 0:
        data = bpy.data.pointclouds.new(obj.name)
        data[OWNER] = owner
        for mat in old.materials:
            data.materials.append(mat)
        obj.data = data
        remove_owned_data(old,owner)
        return
    group = bpy.data.node_groups.new('Open3D temporary point allocation','GeometryNodeTree')
    mod = None
    new = None
    try:
        group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        out = group.nodes.new('NodeGroupOutput')
        points = group.nodes.new('GeometryNodePoints')
        points.inputs['Count'].default_value = count
        group.links.new(points.outputs['Points'],out.inputs['Geometry'])
        # Use a temporary object, so user modifiers on the persistent object
        # are not part of allocation and never get applied or removed.
        tmp_data = bpy.data.pointclouds.new('Open3D temporary points')
        tmp = bpy.data.objects.new('Open3D temporary points',tmp_data)
        try:
            context.scene.collection.objects.link(tmp)
            mod = tmp.modifiers.new('Allocate points','NODES')
            mod.node_group = group
            depsgraph = context.evaluated_depsgraph_get()
            depsgraph.update()
            evaluated = tmp.evaluated_get(depsgraph)
            new = evaluated.data.copy()
            if len(new.points) != count:
                raise RuntimeError('Native point allocation returned wrong point count')
            new[OWNER] = owner
            for mat in old.materials:
                new.materials.append(mat)
            obj.data = new
            new = None
        finally:
            bpy.data.objects.remove(tmp,do_unlink=True)
            if tmp_data.users == 0:
                bpy.data.pointclouds.remove(tmp_data)
    finally:
        if new is not None and new.users == 0:
            bpy.data.pointclouds.remove(new)
        bpy.data.node_groups.remove(group)
    remove_owned_data(old,owner)


def write_cloud(obj, cloud, radius, fallback, owner, context, material=None, radius_values=None, color_values=None):
    points = np.asarray(cloud.points,dtype=np.float32)
    if not np.isfinite(points).all() or not np.isfinite(radius) or radius < 0:
        raise ValueError('Coordinates and nonnegative radius must be finite')
    radii = match_values(radius_values,len(points))
    if radii is None:
        radii = np.full(len(points),radius,dtype=np.float32)
    if np.any(radii < 0):
        raise ValueError('Point radii must be nonnegative')
    override = match_values(color_values,len(points),4)
    if override is not None:
        color = rgba(override)
    else:
        color = np.ones((len(points),4),dtype=np.float32)
        color[:,:3] = np.asarray(cloud.colors) if cloud.has_colors() else fallback[:3]
    normals = np.asarray(cloud.normals,dtype=np.float32) if cloud.has_normals() else None
    if not np.isfinite(color).all() or (normals is not None and not np.isfinite(normals).all()):
        raise ValueError('Point colors and normals must be finite Float32 values')
    allocate_points(obj,len(points),owner,context)
    data = obj.data
    if len(points):
        data.attributes['position'].data.foreach_set('vector',points.ravel())
    rad = data.attributes.get('radius') or data.attributes.new('radius','FLOAT','POINT')
    rad.data.foreach_set('value',radii)
    attr = data.attributes.get('Color') or data.attributes.new('Color','FLOAT_COLOR','POINT')
    attr.data.foreach_set('color',color.ravel())
    normal = data.attributes.get('normal_o3d')
    if normals is not None:
        normal = normal or data.attributes.new('normal_o3d','FLOAT_VECTOR','POINT')
        normal.data.foreach_set('vector',normals.ravel())
    elif normal is not None:
        data.attributes.remove(normal)
    if material is not None:
        if not len(data.materials):
            data.materials.append(material)
        else:
            data.materials[0] = material
    data.update_tag()


from sverchok_open3d.utils.viewer_conventions import viewer_color, new_object_name, slot_name, detach_objects


class SvO3PointCloudObjectViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Create persistent native PointCloud objects (not vertex-only meshes)."""
    bl_idname = 'SvO3PointCloudObjectViewerNode'
    bl_label = 'Point Cloud Object Viewer'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    owner: StringProperty(default='',options={'HIDDEN'})
    object_name: StringProperty(name='Name',default='Open3D Points',update=updateNode)
    activate: BoolProperty(name='Active',default=True,update=updateNode)
    radius: FloatProperty(name='Radius',default=.02,min=0,precision=4,update=updateNode)
    point_color: FloatVectorProperty(name='Default Color',subtype='COLOR',size=3,min=0,max=1,default=(.7,.7,.7),update=updateNode)
    collection: PointerProperty(name='Collection',type=bpy.types.Collection,update=updateNode)
    material: PointerProperty(name='Material',type=bpy.types.Material,update=updateNode)

    @property
    def sv_default_color(self):
        return viewer_color()

    def sv_init(self,context):
        self.owner = uuid.uuid4().hex
        self.object_name = new_object_name()
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud')
        self.inputs.new('SvStringsSocket','Radius')
        self.inputs.new('SvColorSocket','Colors')
        self.outputs.new('SvObjectSocket','Objects')

    def sv_copy(self,node):
        self.owner = uuid.uuid4().hex
        self.object_name = new_object_name()

    def owned_objects(self):
        if not self.owner:
            return []
        return [o for o in bpy.data.objects if o.type == 'POINTCLOUD' and o.get(OWNER)==self.owner]

    def remove_object(self,obj):
        data = obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        remove_owned_data(data,self.owner)

    def sv_free(self):
        detach_objects(self.owned_objects(),OWNER,SLOT,self.owner)

    def show_viewport(self,is_show):
        for obj in self.owned_objects():
            obj.hide_viewport = not (is_show and self.activate)

    def draw_buttons(self,context,layout):
        layout.prop(self,'activate',toggle=True)
        layout.prop(self,'object_name')
        if not self.inputs['Radius'].is_linked:
            layout.prop(self,'radius')
        if not self.inputs['Colors'].is_linked:
            layout.prop(self,'point_color')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'collection')
        layout.prop(self,'material')

    def sync_clouds(self,clouds,context,radii=None,colors=None):
        if not self.owner:
            self.owner = uuid.uuid4().hex
        previous = {}
        for obj in self.owned_objects():
            previous.setdefault(obj.get(SLOT),[]).append(obj)
        result = []
        collection = self.collection or context.scene.collection
        for i,cloud in enumerate(clouds):
            candidates = previous.get(i,[])
            created = not candidates
            if candidates:
                obj = candidates.pop(0)
            else:
                data = bpy.data.pointclouds.new(self.object_name)
                data[OWNER] = self.owner
                obj = bpy.data.objects.new(self.object_name,data)
                obj[OWNER] = self.owner
                obj[SLOT] = i
            try:
                write_cloud(obj,cloud,self.radius,self.point_color,self.owner,context,self.material,
                            attribute_group(radii,i),attribute_group(colors,i))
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
        radii = self.inputs['Radius'].sv_get(deepcopy=False,default=[]) if self.inputs['Radius'].is_linked else None
        colors = self.inputs['Colors'].sv_get(deepcopy=False,default=[]) if self.inputs['Colors'].is_linked else None
        objects = self.sync_clouds(list(flatten_clouds(data)),bpy.context,radii,colors)
        if self.outputs[0].is_linked:
            self.outputs[0].sv_set(objects)


register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudObjectViewerNode,))
