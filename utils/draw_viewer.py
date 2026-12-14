"""Shared Open3D preview helpers, using Sverchok Viewer Draw+ shaders.

The draw backend comes from Sverchok rather than compiling a second set of
point, line and face shaders. GPU objects are created only on viewport redraw.
"""
from types import SimpleNamespace
import uuid
from inspect import signature
import bpy
import gpu
import numpy as np
from sverchok.nodes.viz.viewer_draw_mk5 import (
    expand_points, expand_segments, vertex_normals, view_3d_geom,
    get_shader, _batch, _draw_lines, view_info, SHADE_MODES,
)
from sverchok_open3d.utils.point_cloud_viewer import attribute_group, match_values, rgba
from sverchok_open3d.utils.viewer_conventions import new_object_name, slot_name, detach_objects, viewer_color


_INSTANCED_SHADER_API = 'instanced' in signature(get_shader).parameters


def geometry():
    # Viewer Draw+ gained instanced rendering; Open3D previews already contain
    # world-space vertices and deliberately use the non-instanced shader path.
    return SimpleNamespace(points=None, lines=None, faces=None, batches={},
                           custom_shader=None, instances=None, instance_texture=None)


def config(**kwargs):
    values = dict(point_size=3,line_width=1,shade_mode='flat',
                  light=(.2,.6,.4),face_culling='NONE',dashed=False,dash=(0.,0.),
                  depth_offset=.002,see_through_edges=True,tint_back_faces=False,
                  custom_ns=None,xray=False)
    values.update(kwargs)
    return SimpleNamespace(**values)


def draw_preview(context,args):
    if not context.space_data.overlay.show_overlays:
        return
    geom,cfg=args
    if not cfg.xray:
        view_3d_geom(context,(geom,cfg))
        return
    rd,region=context.region_data,context.region
    if rd is None or region is None:
        return
    vp=rd.perspective_matrix
    viewport=(float(region.width),float(region.height))
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    gpu.state.depth_mask_set(False)
    try:
        if geom.faces is not None:
            f=geom.faces
            shader=get_shader('face')
            batch=_batch(geom,'faces',shader,{'pos':f.pos,'nrm':f.nrm,'color':f.color},f.idx)
            shader.bind()
            shader.uniform_float('viewProjectionMatrix',vp)
            shader.uniform_float('lightDir',(*cfg.light,0.))
            shader.uniform_float('viewInfo',view_info(rd))
            shader.uniform_int('shadeMode',SHADE_MODES[cfg.shade_mode])
            if _INSTANCED_SHADER_API:
                shader.uniform_bool('tintBackFaces',cfg.tint_back_faces)
            batch.draw(shader)
        if geom.lines is not None:
            _draw_lines(geom,cfg,vp,viewport,0.)
        if geom.points is not None:
            p=geom.points
            shader=get_shader('point')
            batch=_batch(geom,'points',shader,{'pos':p.pos,'corner':p.corner,'color':p.color},p.idx)
            shader.bind()
            shader.uniform_float('viewProjectionMatrix',vp)
            shader.uniform_float('viewportSize',viewport)
            shader.uniform_float('pointSize',float(cfg.point_size))
            shader.uniform_float('depthBias',0.)
            batch.draw(shader)
    finally:
        gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set('NONE')
        gpu.state.blend_set('NONE')


def sample_indices(total,limit):
    if limit <= 0 or limit >= total:
        return None
    return (np.arange(limit,dtype=np.int64)*total)//limit


def domain_colors(groups,mesh_index,count,per_element,ids=None):
    """Match colors per geometry or per element, retaining source indexing."""
    if groups is None or not len(groups):
        return None
    if per_element:
        values=match_values(attribute_group(groups,mesh_index),count,4,indices=ids)
    else:
        values=match_values(groups[0],1,4,indices=np.array([mesh_index],dtype=np.int64))
        if values is not None:
            values=np.broadcast_to(values,(count if ids is None else len(ids),values.shape[1]))
    return rgba(values) if values is not None else None


def random_colors(mesh_index,count,seed,per_element,ids=None):
    """Stable seeded colors by source element, independent of preview budget."""
    n=count if ids is None else len(ids)
    if per_element:
        key=np.arange(count,dtype=np.uint64) if ids is None else np.asarray(ids,dtype=np.uint64)
    else:
        key=np.zeros(1,dtype=np.uint64)
    with np.errstate(over='ignore'):
        key=key+np.uint64(seed)+np.uint64(mesh_index+1)*np.uint64(0x9E3779B97F4A7C15)
        key=(key^(key>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9)
        key=(key^(key>>np.uint64(27)))*np.uint64(0x94D049BB133111EB)
        key=key^(key>>np.uint64(31))
    color=np.ones((len(key),4),dtype=np.float32)
    for channel in range(3):
        color[:,channel]=((key>>np.uint64(channel*16))&np.uint64(65535)).astype(np.float32)/65535
    return color if per_element else np.broadcast_to(color,(n,4)).copy()


def uniform_color(value,n):
    color=np.ones((n,4),dtype=np.float32)
    color[:,:len(value)]=value
    return color


def read_colors(node,name):
    s=node.inputs[name]
    return s.sv_get(deepcopy=False,default=[]) if s.is_linked else None


def draw_bake_button(node,layout):
    row=layout.row(align=True)
    row.enabled=node.inputs[0].is_linked
    op=row.operator('node.sv_bake_objects',text='B A K E',icon='OUTLINER_OB_MESH')
    op.node_name=node.name
    op.tree_name=node.id_data.name


def bake_geometry(sources,point_cloud=False,smooth=False,radius=.02,fallback=(.7,.7,.7),
                  color_groups=None,per_point=True,random_seed=None,use_colors=True):
    """Bake the full source as independent native objects, with no live owner."""
    from sverchok_open3d.nodes.point_cloud import point_cloud_object_viewer as pc
    from sverchok_open3d.nodes.triangle_mesh import triangle_mesh_object_viewer as tm
    module=pc if point_cloud else tm
    datablocks=bpy.data.pointclouds if point_cloud else bpy.data.meshes
    owner=uuid.uuid4().hex
    name=new_object_name()
    objects=[]
    try:
        for i,source in enumerate(sources):
            label=slot_name(name,i)
            data=datablocks.new(label)
            data[module.OWNER]=owner
            obj=bpy.data.objects.new(label,data)
            objects.append(obj)
            if point_cloud:
                n=len(source.points)
                colors=(random_colors(i,n,random_seed,per_point) if random_seed is not None else
                        domain_colors(color_groups,i,n,per_point))
                if colors is None and not use_colors:
                    colors=uniform_color(fallback,n)
                pc.write_cloud(obj,source,radius,fallback,owner,bpy.context,color_values=colors)
            else:
                tm.write_mesh(obj,source,owner,smooth=smooth)
            bpy.context.scene.collection.objects.link(obj)
        detach_objects(objects,module.OWNER,module.SLOT,owner)
    except Exception:
        for obj in objects:
            data=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if not data.users:
                datablocks.remove(data)
        raise
    return objects
