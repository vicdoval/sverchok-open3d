"""GPU viewport-only viewer for Open3D point clouds."""
import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from bpy.props import BoolProperty, IntProperty, FloatProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, node_id
from sverchok.ui.bgl_callback_3dview import callback_enable, callback_disable
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.point_cloud_viewer import attribute_group, match_values, rgba

_active = set()


def flatten_clouds(data):
    if isinstance(data,o3d.geometry.PointCloud):
        yield data
    elif isinstance(data,(list,tuple)):
        for item in data:
            yield from flatten_clouds(item)
    else:
        raise TypeError('Expected Open3D PointCloud data')


def prepare_points(clouds, color, use_colors=True, max_points=1000000, color_groups=None):
    """Sample across the entire input deterministically and retain point colors."""
    clouds = list(clouds)
    counts = [len(c.points) for c in clouds]
    total = sum(counts)
    limit = min(total,max_points) if max_points > 0 else total
    if not limit:
        return np.empty((0,3),dtype=np.float32),np.empty((0,4),dtype=np.float32)
    positions = np.empty((limit,3),dtype=np.float32)
    colors = np.ones((limit,4),dtype=np.float32)
    colors[:,:3] = color[:3]
    # Avoid allocating integer indices or gathering copies for full-resolution input.
    full = limit == total
    selected = None if full else (np.arange(limit,dtype=np.int64)*total)//limit
    offset = 0
    for i,(cloud,count) in enumerate(zip(clouds,counts)):
        if full:
            a,b = offset,offset+count
            ids = None
        else:
            a,b = np.searchsorted(selected,[offset,offset+count])
            ids = selected[a:b]-offset
        p = np.asarray(cloud.points)
        positions[a:b] = p if full else p[ids]
        override = match_values(attribute_group(color_groups,i),count,4,indices=ids)
        if override is not None:
            colors[a:b] = rgba(override)
        elif use_colors and cloud.has_colors():
            c = np.asarray(cloud.colors)
            colors[a:b,:3] = c if full else c[ids]
        offset += count
    # The common all-finite path avoids a per-point mask and two full copies.
    if not (np.isfinite(positions).all() and np.isfinite(colors).all()):
        valid = np.isfinite(positions).all(axis=1) & np.isfinite(colors).all(axis=1)
        positions,colors = positions[valid],colors[valid]
    np.clip(colors,0,1,out=colors)
    return positions,colors


def prepare_normal_lines(clouds, length=.1, max_normals=10000):
    """Independent deterministic preview of existing, normalized normals."""
    if not np.isfinite(length) or length < 0:
        raise ValueError('Normal Length must be finite and nonnegative')
    if length == 0:
        return np.empty((0,3),dtype=np.float32)
    clouds = [cloud for cloud in clouds if cloud.has_normals()]
    counts = [len(c.points) for c in clouds]
    total = sum(counts)
    limit = min(total,max_normals) if max_normals>0 else total
    if not limit:
        return np.empty((0,3),dtype=np.float32)
    selected = None if limit==total else (np.arange(limit,dtype=np.int64)*total)//limit
    lines = np.empty((limit,2,3),dtype=np.float32)
    offset = written = 0
    for cloud,count in zip(clouds,counts):
        points = np.asarray(cloud.points)
        normals = np.asarray(cloud.normals)
        if selected is not None:
            a,b = np.searchsorted(selected,[offset,offset+count])
            ids = selected[a:b]-offset
            points,normals = points[ids],normals[ids]
        offset += count
        magnitude = np.linalg.norm(normals,axis=1)
        valid = np.isfinite(points).all(axis=1) & np.isfinite(magnitude) & (magnitude>0)
        points = points[valid]
        end = points + normals[valid]/magnitude[valid,None]*length
        # GPU vertices are Float32; discard overflow rather than passing invalid data.
        with np.errstate(over='ignore',invalid='ignore'):
            p = points.astype(np.float32)
            q = end.astype(np.float32)
        valid = np.isfinite(p).all(axis=1) & np.isfinite(q).all(axis=1)
        n = int(valid.sum())
        lines[written:written+n,0] = p[valid]
        lines[written:written+n,1] = q[valid]
        written += n
    return lines[:written].reshape(-1,3)


class DrawData:
    """CPU snapshot; build the GPU batch lazily in an actual viewport context."""
    def __init__(self,positions,colors,size,xray,normal_lines=None,normal_color=(1.,.5,.1,1.),show_points=True):
        self.positions = positions
        self.colors = colors
        self.size = size
        self.xray = xray
        self.shader = None
        self.batch = None
        self.normal_lines = normal_lines
        self.normal_color = normal_color
        self.normal_shader = None
        self.normal_batch = None
        self.show_points = show_points

    def draw(self):
        if self.show_points and self.batch is None:
            self.shader = gpu.shader.from_builtin('SMOOTH_COLOR')
            self.batch = batch_for_shader(self.shader,'POINTS',
                {'pos':self.positions,'color':self.colors})
        if self.normal_batch is None and self.normal_lines is not None and len(self.normal_lines):
            self.normal_shader = gpu.shader.from_builtin('UNIFORM_COLOR')
            self.normal_batch = batch_for_shader(self.normal_shader,'LINES',{'pos':self.normal_lines})
        gpu.state.depth_test_set('NONE' if self.xray else 'LESS_EQUAL')
        gpu.state.point_size_set(self.size)
        try:
            if self.batch is not None:
                self.shader.bind()
                self.batch.draw(self.shader)
            if self.normal_batch is not None:
                self.normal_shader.bind()
                self.normal_shader.uniform_float('color',self.normal_color)
                self.normal_batch.draw(self.normal_shader)
        finally:
            gpu.state.point_size_set(1.0)
            gpu.state.depth_test_set('NONE')


def draw_callback(context,data):
    if context.space_data.overlay.show_overlays:
        data.draw()


def disable(node):
    key = node_id(node)
    callback_disable(key)
    _active.discard(key)


class SvO3PointCloudDrawViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Display Open3D points in the 3D viewport without creating objects."""
    bl_idname = 'SvO3PointCloudDrawViewerNode'
    bl_label = 'Point Cloud Draw Viewer'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    activate: BoolProperty(name='Active',default=True,update=updateNode)
    point_size: IntProperty(name='Point Size',default=3,min=1,max=64,update=updateNode)
    use_colors: BoolProperty(name='Cloud Colors',default=True,update=updateNode)
    color: FloatVectorProperty(name='Default Color',subtype='COLOR',size=3,
        min=0,max=1,default=(.7,.7,.7),update=updateNode)
    max_points: IntProperty(name='Max Points',description='0 draws all points',
        default=1000000,min=0,update=updateNode)
    xray: BoolProperty(name='X-Ray',default=False,update=updateNode)

    show_points: BoolProperty(name='Points',default=True,update=updateNode)
    show_normals: BoolProperty(name='Normals',default=False,update=updateNode)
    normal_length: FloatProperty(name='Normal Length',default=.1,min=0,update=updateNode)
    max_normals: IntProperty(name='Max Normals',description='0 draws all existing normals',
        default=10000,min=0,update=updateNode)
    normal_color: FloatVectorProperty(name='Normal Color',subtype='COLOR',size=4,
        min=0,max=1,default=(1.,.5,.1,1.),update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','Point Cloud')
        self.inputs.new('SvColorSocket','Colors')

    def draw_buttons(self,context,layout):
        layout.prop(self,'activate',toggle=True)
        layout.prop(self,'show_points')
        if self.show_points:
            layout.prop(self,'point_size')
        layout.prop(self,'show_normals')
        if self.show_normals:
            layout.prop(self,'normal_length')
            layout.prop(self,'normal_color')
        layout.prop(self,'use_colors')
        layout.prop(self,'color')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'max_points')
        layout.prop(self,'max_normals')
        layout.prop(self,'xray')

    def process(self):
        if bpy.app.background:
            return
        disable(self)
        if not (self.activate and self.id_data.sv_show and self.inputs[0].is_linked):
            return
        data = self.inputs[0].sv_get(deepcopy=False,default=[])
        color_groups = self.inputs['Colors'].sv_get(deepcopy=False,default=[]) if self.inputs['Colors'].is_linked else None
        clouds = list(flatten_clouds(data))
        if self.show_points:
            positions,colors = prepare_points(clouds,self.color,self.use_colors,self.max_points,color_groups)
        else:
            positions,colors = np.empty((0,3),dtype=np.float32),np.empty((0,4),dtype=np.float32)
        lines = prepare_normal_lines(clouds,self.normal_length,self.max_normals) if self.show_normals else None
        if not len(positions) and (lines is None or not len(lines)):
            return
        key = node_id(self)
        callback_enable(key,{'tree_name':self.id_data.name,
            'custom_function':draw_callback,
            'args':DrawData(positions,colors,self.point_size,self.xray,lines,tuple(self.normal_color),bool(len(positions)))})
        _active.add(key)

    def show_viewport(self,is_show):
        if is_show and self.activate:
            self.process()
        else:
            disable(self)

    def sv_free(self):
        disable(self)


def register():
    bpy.utils.register_class(SvO3PointCloudDrawViewerNode)


def unregister():
    for key in list(_active):
        callback_disable(key)
    _active.clear()
    bpy.utils.unregister_class(SvO3PointCloudDrawViewerNode)
