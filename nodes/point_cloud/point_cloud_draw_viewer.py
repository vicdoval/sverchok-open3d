"""GPU viewport-only viewer for Open3D point clouds."""
import bpy
import numpy as np
from bpy.props import BoolProperty, IntProperty, FloatProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, node_id
from sverchok.ui.bgl_callback_3dview import callback_enable, callback_disable
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.draw_viewer import (
    geometry, config, draw_preview, expand_points, expand_segments, domain_colors,
    random_colors, uniform_color, read_colors, draw_bake_button, bake_geometry, viewer_color,
)

_active = set()


def flatten_clouds(data):
    if isinstance(data,o3d.geometry.PointCloud):
        yield data
    elif isinstance(data,(list,tuple)):
        for item in data:
            yield from flatten_clouds(item)
    else:
        raise TypeError('Expected Open3D PointCloud data')


def prepare_points(clouds, color, use_colors=True, max_points=1000000, color_groups=None, per_point=True, random_seed=None):
    """Sample across the entire input deterministically and retain point colors."""
    clouds = list(clouds)
    counts = [len(c.points) for c in clouds]
    total = sum(counts)
    limit = min(total,max_points) if max_points > 0 else total
    if not limit:
        return np.empty((0,3),dtype=np.float32),np.empty((0,4),dtype=np.float32)
    positions = np.empty((limit,3),dtype=np.float32)
    colors = np.ones((limit,4),dtype=np.float32)
    colors[:,:len(color)] = color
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
        override = (random_colors(i,count,random_seed,per_point,ids) if random_seed is not None else
                    domain_colors(color_groups,i,count,per_point,ids))
        if override is not None:
            colors[a:b] = override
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


def build_cloud_preview(clouds,cfg,color_groups=None):
    """Reuse the round points and screen-space line renderer of Viewer Draw+."""
    geom=geometry()
    clouds=list(clouds)
    if cfg.draw_points:
        p,c=prepare_points(clouds,cfg.point_color,cfg.use_colors,cfg.max_points,
                           color_groups,cfg.color_per_point,cfg.seed if cfg.random else None)
        if len(p):
            geom.points=expand_points(p,c)
    if cfg.draw_normals:
        lines=prepare_normal_lines(clouds,cfg.normal_length,cfg.max_normals)
        if len(lines):
            a,b=lines[::2],lines[1::2]
            c=uniform_color(cfg.normal_color,len(a))
            geom.lines=expand_segments(a,b,c,c)
    return geom


def disable(node):
    key = node_id(node)
    callback_disable(key)
    _active.discard(key)


class SvO3PointCloudDrawViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Display Open3D points in the 3D viewport without creating objects."""
    bl_idname = 'SvO3PointCloudDrawViewerNode'
    bl_label = 'Point Cloud Draw Viewer'
    bl_icon = 'HIDE_OFF'
    sv_icon = 'SV_DRAW_VIEWER'
    sv_dependencies = ['open3d']
    activate: BoolProperty(name='Show',default=True,update=updateNode)
    point_size: IntProperty(name='Point Size',default=3,min=1,max=64,update=updateNode)
    normal_width: IntProperty(name='Normal Width',default=1,min=1,max=64,update=updateNode)
    use_colors: BoolProperty(name='Source Colors',default=True,update=updateNode)
    point_color: FloatVectorProperty(name='Point Color',subtype='COLOR',size=4,
        min=0,max=1,default=(.9,.9,.95,1),update=updateNode)
    color_per_point: BoolProperty(name='Color per Point',default=True,update=updateNode)
    random_point_colors: BoolProperty(name='Random Colors',default=False,update=updateNode)
    random_seed: IntProperty(name='Seed',default=1,min=0,update=updateNode)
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
    bake_radius: FloatProperty(name='Bake Radius',description='Native point radius in scene units',
        default=.02,min=0,precision=4,update=updateNode)

    @property
    def sv_default_color(self):
        return viewer_color()

    def sv_init(self,context):
        self.width=210
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud')
        self.sv_new_input('SvColorSocket','Colors',custom_draw='draw_color_socket',prop_name='point_color')

    def draw_color_socket(self,socket,context,layout):
        layout.prop(self,'show_points',text='',icon='VERTEXSEL')
        layout.prop(self,'color_per_point',text='',icon='COLOR')
        layout.prop(self,'random_point_colors',text='',icon='MOD_NOISE')
        if self.random_point_colors:
            layout.prop(self,'random_seed',text='')
            return
        layout.prop(self,'use_colors',text='',icon='VPAINT_HLT')
        if socket.is_linked:
            layout.label(text=socket.name)
        else:
            layout.prop(self,'point_color',text='')

    def draw_buttons(self,context,layout):
        row=layout.row(align=True)
        row.prop(self,'activate',text='',icon='HIDE_OFF' if self.activate else 'HIDE_ON')
        row.prop(self,'show_points',text='',icon='VERTEXSEL',toggle=True)
        row.prop(self,'show_normals',text='',icon='NORMALS_VERTEX',toggle=True)
        row.prop(self,'xray',text='',icon='XRAY',toggle=True)
        if self.show_points:
            layout.prop(self,'point_size',text='Points px')
        if self.show_normals:
            row=layout.row(align=True)
            row.prop(self,'normal_length',text='Length')
            row.prop(self,'normal_width',text='px')
            layout.prop(self,'normal_color',text='')
        draw_bake_button(self,layout)

    def draw_buttons_ext(self,context,layout):
        self.draw_buttons(context,layout)
        layout.prop(self,'max_points')
        layout.prop(self,'max_normals')
        layout.prop(self,'bake_radius')

    def create_config(self):
        return config(draw_points=self.show_points,draw_normals=self.show_normals,
            point_size=self.point_size,line_width=self.normal_width,xray=self.xray,
            point_color=tuple(self.point_color),use_colors=self.use_colors,
            random=self.random_point_colors,seed=self.random_seed,color_per_point=self.color_per_point,
            max_points=self.max_points,max_normals=self.max_normals,
            normal_length=self.normal_length,normal_color=tuple(self.normal_color))

    def bake(self):
        data=self.inputs[0].sv_get(deepcopy=False,default=[])
        return bake_geometry(flatten_clouds(data),point_cloud=True,radius=self.bake_radius,
            fallback=tuple(self.point_color),color_groups=read_colors(self,'Colors'),
            per_point=self.color_per_point,random_seed=self.random_seed if self.random_point_colors else None,
            use_colors=self.use_colors)

    def process(self):
        if bpy.app.background:
            return
        disable(self)
        if not (self.activate and self.id_data.sv_show and self.inputs[0].is_linked):
            return
        data=self.inputs[0].sv_get(deepcopy=False,default=[])
        cfg=self.create_config()
        geom=build_cloud_preview(flatten_clouds(data),cfg,read_colors(self,'Colors'))
        if not (geom.points or geom.lines):
            return
        key=node_id(self)
        callback_enable(key,{'tree_name':self.id_data.name,'custom_function':draw_preview,'args':(geom,cfg)})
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
