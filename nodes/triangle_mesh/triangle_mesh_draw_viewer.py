"""Direct indexed GPU preview of Open3D triangle meshes."""
import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from bpy.props import BoolProperty, IntProperty, FloatVectorProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import node_id, updateNode
from sverchok.ui.bgl_callback_3dview import callback_enable, callback_disable
from .triangle_mesh_object_viewer import flatten_meshes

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


def prepare_meshes(meshes, color, use_colors=True, max_triangles=1000000, draw_edges=False):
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
    for mesh,count in zip(meshes,counts):
        if selected is None:
            triangles = np.asarray(mesh.triangles,dtype=np.int32)
        else:
            a,b = np.searchsorted(selected,[offset,offset+count])
            triangles = np.asarray(mesh.triangles)[selected[a:b]-offset]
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
        result.append((vertices,indices,colors,edges))
    return result


class DrawData:
    def __init__(self,meshes,faces,edges,edge_color,xray):
        self.meshes = meshes
        self.faces = faces
        self.edges = edges
        self.edge_color = edge_color
        self.xray = xray
        self.face_shader = self.edge_shader = None
        self.batches = None

    def draw(self):
        if self.batches is None:
            self.batches = []
            if self.faces:
                self.face_shader = gpu.shader.from_builtin('SMOOTH_COLOR')
            if self.edges:
                self.edge_shader = gpu.shader.from_builtin('UNIFORM_COLOR')
            for vertices,triangles,colors,edges in self.meshes:
                face_batch = batch_for_shader(self.face_shader,'TRIS',
                    {'pos':vertices,'color':colors},indices=triangles) if self.faces else None
                edge_batch = batch_for_shader(self.edge_shader,'LINES',
                    {'pos':vertices},indices=edges) if self.edges and edges is not None and len(edges) else None
                self.batches.append((face_batch,edge_batch))
        gpu.state.depth_test_set('NONE' if self.xray else 'LESS_EQUAL')
        try:
            if self.face_shader is not None:
                self.face_shader.bind()
                for face,_ in self.batches:
                    if face is not None:
                        face.draw(self.face_shader)
            if self.edge_shader is not None:
                self.edge_shader.bind()
                self.edge_shader.uniform_float('color',self.edge_color)
                for _,edge in self.batches:
                    if edge is not None:
                        edge.draw(self.edge_shader)
        finally:
            gpu.state.depth_test_set('NONE')


def draw_callback(context,data):
    if context.space_data.overlay.show_overlays:
        data.draw()


def disable(node):
    key = node_id(node)
    callback_disable(key)
    _active.discard(key)


class SvO3TriangleMeshDrawViewerNode(bpy.types.Node,SverchCustomTreeNode):
    """Display Open3D triangles directly without creating Blender objects."""
    bl_idname = 'SvO3TriangleMeshDrawViewerNode'
    bl_label = 'Triangle Mesh Draw Viewer'
    bl_icon = 'MESH_DATA'
    sv_dependencies = ['open3d']
    activate: BoolProperty(name='Active',default=True,update=updateNode)
    show_faces: BoolProperty(name='Faces',default=True,update=updateNode)
    show_edges: BoolProperty(name='Edges',default=False,update=updateNode)
    use_colors: BoolProperty(name='Mesh Colors',default=True,update=updateNode)
    color: FloatVectorProperty(name='Face Color',subtype='COLOR',size=4,min=0,max=1,
        default=(.7,.7,.7,1),update=updateNode)
    edge_color: FloatVectorProperty(name='Edge Color',subtype='COLOR',size=4,min=0,max=1,
        default=(.15,.15,.15,1),update=updateNode)
    max_triangles: IntProperty(name='Max Triangles',description='0 draws all triangles',
        default=1000000,min=0,update=updateNode)
    xray: BoolProperty(name='X-Ray',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3TriangleMeshSocket','Mesh')

    def draw_buttons(self,context,layout):
        layout.prop(self,'activate',toggle=True)
        layout.prop(self,'show_faces')
        if self.show_faces:
            layout.prop(self,'use_colors')
            layout.prop(self,'color')
        layout.prop(self,'show_edges')
        if self.show_edges:
            layout.prop(self,'edge_color')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'max_triangles')
        layout.prop(self,'xray')

    def process(self):
        if bpy.app.background:
            return
        disable(self)
        if not (self.activate and self.id_data.sv_show and self.inputs[0].is_linked):
            return
        if not (self.show_faces or self.show_edges):
            return
        data = self.inputs[0].sv_get(deepcopy=False,default=[])
        buffers = prepare_meshes(flatten_meshes(data),self.color,self.use_colors,self.max_triangles,self.show_edges)
        if not buffers:
            return
        key = node_id(self)
        callback_enable(key,{'tree_name':self.id_data.name,'custom_function':draw_callback,
            'args':DrawData(buffers,self.show_faces,self.show_edges,tuple(self.edge_color),self.xray)})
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
