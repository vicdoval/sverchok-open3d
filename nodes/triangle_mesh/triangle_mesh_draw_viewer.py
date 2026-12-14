"""Direct indexed GPU preview of Open3D triangle meshes."""
import bpy
import numpy as np
from bpy.props import BoolProperty, IntProperty, FloatVectorProperty, FloatProperty, EnumProperty
from types import SimpleNamespace
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import node_id, updateNode
from sverchok.ui.bgl_callback_3dview import callback_enable, callback_disable
from .triangle_mesh_object_viewer import flatten_meshes
from sverchok_open3d.utils.draw_viewer import (
    geometry, config, draw_preview, expand_points, expand_segments, vertex_normals,
    sample_indices, domain_colors, random_colors, uniform_color, read_colors,
    draw_bake_button, bake_geometry, viewer_color,
)

_active = set()


def unique_triangle_edges(indices):
    """Deduplicate nonnegative int32 endpoints using packed uint64 keys."""
    if not len(indices):
        return np.empty((0,2),dtype=np.int32)
    keys = np.empty(3*len(indices),dtype=np.uint64)
    for i,j in ((0,1),(1,2),(2,0)):
        a,b = indices[:,i],indices[:,j]
        part = keys[i*len(indices):(i+1)*len(indices)]
        part[:] = np.minimum(a,b)
        part <<= np.uint64(32)
        part |= np.maximum(a,b).astype(np.uint64)
    keys.sort()
    keep = np.empty(len(keys),dtype=bool)
    keep[0] = True
    keep[1:] = keys[1:] != keys[:-1]
    keys = keys[keep]
    edges = np.empty((len(keys),2),dtype=np.int32)
    edges[:,0] = keys >> np.uint64(32)
    edges[:,1] = keys & np.uint64(0xffffffff)
    return edges


def prepare_meshes(meshes, color, use_colors=True, max_triangles=1000000, draw_edges=False, with_ids=False):
    """Global deterministic triangle sampling, compact indexed buffers per mesh."""
    meshes = list(meshes)
    counts = [len(mesh.triangles) for mesh in meshes]
    total = sum(counts)
    limit = min(total,max_triangles) if max_triangles>0 else total
    if not limit:
        return []
    selected = None if limit==total else (np.arange(limit,dtype=np.int64)*total)//limit
    result = []
    offset = 0
    for mesh_index,(mesh,count) in enumerate(zip(meshes,counts)):
        face_ids = None
        if selected is None:
            triangles = np.asarray(mesh.triangles,dtype=np.int32)
        else:
            a,b = np.searchsorted(selected,[offset,offset+count])
            face_ids = selected[a:b]-offset
            triangles = np.asarray(mesh.triangles)[face_ids]
        offset += count
        if not len(triangles):
            continue
        points = np.asarray(mesh.vertices)
        if triangles.min()<0 or triangles.max()>=len(points):
            raise ValueError('Triangle indices out of bounds')
        # Compact sampled triangles. For full resolution, preserve source indexing.
        if selected is None:
            vertices = np.array(points,dtype=np.float32,order='C',copy=True)
            indices = np.array(triangles,dtype=np.int32,order='C',copy=True)
            source_ids = None
        else:
            source_ids,inverse = np.unique(triangles,return_inverse=True)
            vertices = np.array(points[source_ids],dtype=np.float32,order='C')
            indices = inverse.reshape(-1,3).astype(np.int32)
        colors = np.ones((len(vertices),4),dtype=np.float32)
        colors[:] = color
        if use_colors and mesh.has_vertex_colors():
            rgb = np.asarray(mesh.vertex_colors)
            colors[:,:3] = rgb if source_ids is None else rgb[source_ids]
        if not np.isfinite(vertices).all() or not np.isfinite(colors).all():
            raise ValueError('Preview vertices and colors must be finite Float32 values')
        np.clip(colors,0,1,out=colors)
        if draw_edges:
            edges = unique_triangle_edges(indices)
        else:
            edges = None
        row=(vertices,indices,colors,edges)
        result.append(row+(mesh_index,source_ids,face_ids) if with_ids else row)
    return result


def vertex_colors(mesh,index,ids,cfg,groups):
    n=len(mesh.vertices)
    size=n if ids is None else len(ids)
    if cfg.random:
        return random_colors(index,n,cfg.seed,cfg.color_per_point,ids)
    colors=domain_colors(groups,index,n,cfg.color_per_point,ids)
    if colors is None:
        colors=uniform_color(cfg.vertex_color,size)
        if cfg.use_colors and mesh.has_vertex_colors():
            rgb=np.asarray(mesh.vertex_colors)
            colors[:,:3]=rgb if ids is None else rgb[ids]
    if not np.isfinite(colors).all():
        raise ValueError('Vertex colors must be finite')
    return np.clip(colors,0,1)


def edge_keys(edges):
    return (edges[:,0].astype(np.uint64)<<np.uint64(32)) | edges[:,1].astype(np.uint64)


def build_mesh_preview(meshes,cfg,vertex_groups=None,edge_groups=None,face_groups=None):
    """Preserve native triangle indices and source colors, including sampled domains."""
    meshes=list(meshes)
    geom=geometry()
    if cfg.draw_verts:
        counts=[len(m.vertices) for m in meshes]
        selected=sample_indices(sum(counts),cfg.max_vertices)
        points,cols=[],[]
        offset=0
        for i,(mesh,n) in enumerate(zip(meshes,counts)):
            ids=None
            if selected is not None:
                a,b=np.searchsorted(selected,[offset,offset+n])
                ids=selected[a:b]-offset
            offset+=n
            p=np.asarray(mesh.vertices,dtype=np.float32)
            p=p if ids is None else p[ids]
            if len(p):
                if not np.isfinite(p).all():
                    raise ValueError('Vertices must be finite Float32 values')
                points.append(p)
                cols.append(vertex_colors(mesh,i,ids,cfg,vertex_groups))
        if points:
            geom.points=expand_points(np.concatenate(points),np.concatenate(cols))
    if not (cfg.draw_edges or cfg.draw_faces):
        return geom
    buffers=prepare_meshes(meshes,cfg.vertex_color,False,cfg.max_triangles,cfg.draw_edges,with_ids=True)
    edge_counts=[len(row[3]) if row[3] is not None else 0 for row in buffers]
    edge_selection=sample_indices(sum(edge_counts),cfg.max_edges)
    seg_a,seg_b,seg_ca,seg_cb=[],[],[],[]
    f_pos,f_nrm,f_col,f_idx=[],[],[],[]
    offset=face_offset=0
    for (v,t,_,e,i,vids,fids),n_edges in zip(buffers,edge_counts):
        mesh=meshes[i]
        pc=vertex_colors(mesh,i,vids,cfg,vertex_groups) if (
            cfg.edges_use_vertex_color or cfg.faces_use_vertex_color) else None
        if cfg.draw_edges and n_edges:
            eids=None
            if edge_selection is not None:
                a,b=np.searchsorted(edge_selection,[offset,offset+n_edges])
                eids=edge_selection[a:b]-offset
            chosen=e if eids is None else e[eids]
            if len(chosen):
                if cfg.edges_use_vertex_color:
                    ca,cb=pc[chosen[:,0]],pc[chosen[:,1]]
                else:
                    source_eids=eids
                    source_count=n_edges
                    if cfg.color_per_edge and edge_groups is not None and vids is not None:
                        # Edge domain is the sorted undirected edges of the original mesh.
                        original_edges=unique_triangle_edges(np.asarray(mesh.triangles))
                        source_count=len(original_edges)
                        source_eids=np.searchsorted(edge_keys(original_edges),edge_keys(vids[chosen]))
                    ca=domain_colors(edge_groups,i,source_count,cfg.color_per_edge,source_eids)
                    if ca is None:
                        ca=uniform_color(cfg.edge_color,len(chosen))
                    cb=ca
                seg_a.append(v[chosen[:,0]])
                seg_b.append(v[chosen[:,1]])
                seg_ca.append(ca)
                seg_cb.append(cb)
        offset+=n_edges
        if cfg.draw_faces:
            if cfg.shade_mode=='smooth':
                if mesh.has_vertex_normals():
                    normals=np.asarray(mesh.vertex_normals,dtype=np.float32)
                    normals=normals if vids is None else normals[vids]
                    if not np.isfinite(normals).all():
                        raise ValueError('Vertex normals must be finite')
                else:
                    normals=vertex_normals(v,t)
            else:
                normals=np.zeros_like(v)
            if cfg.faces_use_vertex_color:
                fp,fn,fc,fi=v,normals,pc,t
            elif cfg.color_per_face and face_groups is not None:
                fc=domain_colors(face_groups,i,len(mesh.triangles),True,fids)
                if fc is None:
                    fp,fn,fc,fi=v,normals,uniform_color(cfg.face_color,len(v)),t
                else:
                    fp=v[t].reshape(-1,3)
                    fn=normals[t].reshape(-1,3)
                    fc=np.repeat(fc,3,axis=0)
                    fi=np.arange(len(fp),dtype=np.uint32).reshape(-1,3)
            else:
                fc=domain_colors(face_groups,i,len(v),False)
                fp,fn,fc,fi=v,normals,uniform_color(cfg.face_color,len(v)) if fc is None else fc,t
            f_pos.append(fp)
            f_nrm.append(fn)
            f_col.append(fc)
            f_idx.append(fi.astype(np.uint32)+face_offset)
            face_offset+=len(fp)
    if seg_a:
        geom.lines=expand_segments(np.concatenate(seg_a),np.concatenate(seg_b),
                                   np.concatenate(seg_ca),np.concatenate(seg_cb))
    if f_pos:
        geom.faces=SimpleNamespace(pos=np.concatenate(f_pos).astype(np.float32,copy=False),
            nrm=np.concatenate(f_nrm).astype(np.float32,copy=False),
            color=np.concatenate(f_col).astype(np.float32,copy=False),
            idx=np.concatenate(f_idx).astype(np.uint32,copy=False))
        geom.faces.translucent=bool((geom.faces.color[:,3]<.999).any())
    return geom


def disable(node):
    key = node_id(node)
    callback_disable(key)
    _active.discard(key)


class SvO3TriangleMeshDrawViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Display Open3D triangles directly without creating Blender objects."""
    bl_idname = 'SvO3TriangleMeshDrawViewerNode'
    bl_label = 'Triangle Mesh Draw Viewer'
    bl_icon = 'HIDE_OFF'
    sv_icon = 'SV_DRAW_VIEWER'
    sv_dependencies = ['open3d']
    activate: BoolProperty(name='Show',default=True,update=updateNode)
    show_verts: BoolProperty(name='Vertices',default=False,update=updateNode)
    show_faces: BoolProperty(name='Faces',default=True,update=updateNode)
    show_edges: BoolProperty(name='Edges',default=False,update=updateNode)
    point_size: IntProperty(name='Vertex Size',default=3,min=1,max=64,update=updateNode)
    line_width: IntProperty(name='Edge Width',default=1,min=1,max=64,update=updateNode)
    shade_mode: EnumProperty(name='Shading',items=[
        ('flat','Flat','Unlit colors','SNAP_VOLUME',0),
        ('facet','Shaded','Facet lighting','ALIASED',1),
        ('smooth','Smooth','Vertex-normal lighting','ANTIALIASED',2),
        ('normals','Normals','Normal visualization','NORMALS_FACE',3)],
        default='facet',update=updateNode)
    use_colors: BoolProperty(name='Source Vertex Colors',default=True,update=updateNode)
    vertex_color: FloatVectorProperty(name='Vertex Color',subtype='COLOR',size=4,min=0,max=1,
        default=(.9,.9,.95,1),update=updateNode)
    edge_color: FloatVectorProperty(name='Edge Color',subtype='COLOR',size=4,min=0,max=1,
        default=(.9,.7,.25,1),update=updateNode)
    face_color: FloatVectorProperty(name='Face Color',subtype='COLOR',size=4,min=0,max=1,
        default=(.14,.54,.81,1),update=updateNode)
    random_vertex_colors: BoolProperty(name='Random Vertex Colors',default=False,update=updateNode)
    random_seed: IntProperty(name='Seed',default=1,min=0,update=updateNode)
    color_per_point: BoolProperty(name='Color per Vertex',default=False,update=updateNode)
    color_per_edge: BoolProperty(name='Color per Edge',default=False,update=updateNode)
    color_per_face: BoolProperty(name='Color per Face',default=False,update=updateNode)
    edges_use_vertex_color: BoolProperty(name='Edges with Vertex Colors',default=False,update=updateNode)
    faces_use_vertex_color: BoolProperty(name='Faces with Vertex Colors',default=False,update=updateNode)
    max_triangles: IntProperty(name='Max Triangles',description='0 draws all triangles',
        default=1000000,min=0,update=updateNode)
    max_vertices: IntProperty(name='Max Vertices',default=1000000,min=0,update=updateNode)
    max_edges: IntProperty(name='Max Edges',default=500000,min=0,update=updateNode)
    xray: BoolProperty(name='X-Ray',default=False,update=updateNode)
    light: FloatVectorProperty(name='Light Direction',subtype='DIRECTION',size=3,
        default=(.2,.6,.4),update=updateNode)
    depth_offset: FloatProperty(name='Depth Offset',default=.002,min=0,max=.05,precision=4,update=updateNode)

    @property
    def sv_default_color(self):
        return viewer_color()

    def sv_init(self,context):
        self.width=230
        self.inputs.new('SvO3TriangleMeshSocket','O3D Triangle Mesh')
        for name,prop in [('Vertex Color','vertex_color'),('Edge Color','edge_color'),('Face Color','face_color')]:
            self.sv_new_input('SvColorSocket',name,custom_draw='draw_color_socket',prop_name=prop)

    def draw_color_socket(self,socket,context,layout):
        prop=socket.prop_name
        if prop=='vertex_color':
            layout.prop(self,'show_verts',text='',icon='VERTEXSEL')
            layout.prop(self,'color_per_point',text='',icon='COLOR')
            layout.prop(self,'random_vertex_colors',text='',icon='MOD_NOISE')
            if self.random_vertex_colors:
                layout.prop(self,'random_seed',text='')
                return
            layout.prop(self,'use_colors',text='',icon='VPAINT_HLT')
        else:
            edge=prop=='edge_color'
            layout.prop(self,'show_edges' if edge else 'show_faces',text='',icon='EDGESEL' if edge else 'FACESEL')
            layout.prop(self,'color_per_edge' if edge else 'color_per_face',text='',icon='COLOR')
            use='edges_use_vertex_color' if edge else 'faces_use_vertex_color'
            layout.prop(self,use,text='',icon='VPAINT_HLT')
            if getattr(self,use):
                layout.label(text='Vertex Color')
                return
        if socket.is_linked:
            layout.label(text=socket.name)
        else:
            layout.prop(self,prop,text='')

    def draw_buttons(self,context,layout):
        row=layout.row(align=True)
        row.prop(self,'activate',text='',icon='HIDE_OFF' if self.activate else 'HIDE_ON')
        row.prop(self,'shade_mode',expand=True,icon_only=True)
        row=layout.row(align=True)
        row.prop(self,'show_verts',text='',icon='VERTEXSEL',toggle=True)
        row.prop(self,'show_edges',text='',icon='EDGESEL',toggle=True)
        row.prop(self,'show_faces',text='',icon='FACESEL',toggle=True)
        row.prop(self,'xray',text='',icon='XRAY',toggle=True)
        if self.show_verts or self.show_edges:
            row=layout.row(align=True)
            if self.show_verts:
                row.prop(self,'point_size',text='Verts px')
            if self.show_edges:
                row.prop(self,'line_width',text='Edges px')
        draw_bake_button(self,layout)

    def draw_buttons_ext(self,context,layout):
        self.draw_buttons(context,layout)
        layout.prop(self,'light')
        layout.prop(self,'depth_offset')
        layout.prop(self,'max_triangles')
        layout.prop(self,'max_vertices')
        layout.prop(self,'max_edges')

    def create_config(self):
        return config(draw_verts=self.show_verts,draw_edges=self.show_edges,draw_faces=self.show_faces,
            point_size=self.point_size,line_width=self.line_width,shade_mode=self.shade_mode,
            light=tuple(self.light),depth_offset=self.depth_offset,xray=self.xray,
            use_colors=self.use_colors,vertex_color=tuple(self.vertex_color),edge_color=tuple(self.edge_color),
            face_color=tuple(self.face_color),random=self.random_vertex_colors,seed=self.random_seed,
            color_per_point=self.color_per_point,color_per_edge=self.color_per_edge,color_per_face=self.color_per_face,
            edges_use_vertex_color=self.edges_use_vertex_color,faces_use_vertex_color=self.faces_use_vertex_color,
            max_triangles=self.max_triangles,max_vertices=self.max_vertices,max_edges=self.max_edges)

    def bake(self):
        data=self.inputs[0].sv_get(deepcopy=False,default=[])
        return bake_geometry(flatten_meshes(data),smooth=self.shade_mode=='smooth')

    def process(self):
        if bpy.app.background:
            return
        disable(self)
        if not (self.activate and self.id_data.sv_show and self.inputs[0].is_linked):
            return
        if not (self.show_verts or self.show_faces or self.show_edges):
            return
        data=self.inputs[0].sv_get(deepcopy=False,default=[])
        cfg=self.create_config()
        geom=build_mesh_preview(flatten_meshes(data),cfg,read_colors(self,'Vertex Color'),
            read_colors(self,'Edge Color'),read_colors(self,'Face Color'))
        if not (geom.points or geom.lines or geom.faces):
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
    bpy.utils.register_class(SvO3TriangleMeshDrawViewerNode)


def unregister():
    for key in list(_active):
        callback_disable(key)
    _active.clear()
    bpy.utils.unregister_class(SvO3TriangleMeshDrawViewerNode)
