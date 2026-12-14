"""Batched point cloud nearest-neighbor queries."""
import bpy
import numpy as np
from bpy.props import EnumProperty, IntProperty, FloatProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .point_cloud_distance import scalar_socket
from sverchok_open3d.utils.point_cloud_neighbors import format_knn_batch
from sverchok_open3d.utils.point_cloud_index import resolve_index, update_index_input


def search_neighbors(points, queries, k, radius, mode, batch_size, cache):
    queries = np.asarray(queries,dtype=np.float64).reshape(-1,3)
    if not np.isfinite(queries).all():
        raise ValueError('Query coordinates must be finite')
    if k < 1:
        raise ValueError('Neighbor count must be positive')
    if mode == 'HYBRID' and (not np.isfinite(radius) or radius <= 0):
        raise ValueError('Radius must be finite and positive')
    index = resolve_index(points,cache)
    data = index.points
    search = index.search(mode,radius)
    indices, distances, positions = [], [], []
    counts = np.zeros(len(queries),dtype=np.int64)
    k = min(k,len(data))
    if not k:
        return ([np.empty(0,dtype=np.int64) for _ in queries],
                [np.empty(0,dtype=np.float64) for _ in queries],
                [np.empty((0,3),dtype=np.float64) for _ in queries], counts)
    # Limit temporary neighbor records as well as query count.
    step = max(1,min(batch_size,1_000_000//k))
    for start in range(0,len(queries),step):
        end = min(start+step,len(queries))
        q = o3d.core.Tensor(queries[start:end])
        if mode == 'HYBRID':
            ids,d2,n = search.hybrid_search(q,radius,k)
            n = n.numpy()
        else:
            ids,d2 = search.knn_search(q,k)
            n = np.full(end-start,k,dtype=np.int64)
        ids,d2 = ids.numpy(),d2.numpy()
        counts[start:end] = n
        if mode == 'KNN':
            ii,dd,pp = format_knn_batch(data,ids,d2)
            indices.extend(ii)
            distances.extend(dd)
            positions.extend(pp)
            continue
        for row,count in enumerate(n):
            ii = ids[row,:count].astype(np.int64)
            dd = np.sqrt(np.maximum(d2[row,:count],0))
            order = np.lexsort((ii,dd))
            ii,dd = ii[order],dd[order]
            indices.append(ii)
            distances.append(dd)
            positions.append(data[ii])
    return indices,distances,positions,counts


class SvO3PointCloudNeighborsNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """K nearest neighbors or a bounded radius search for each query."""
    bl_idname = 'SvO3PointCloudNeighborsNode'
    bl_label = 'Point Cloud Nearest Neighbors'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry',items=[
        ('CLOUD','Cloud','Build index from point cloud'),
        ('INDEX','Index','Reuse spatial index')],
        default='CLOUD',update=update_index_input)
    mode: EnumProperty(items=[('KNN','K Nearest','Up to K nearest points'),
        ('HYBRID','Radius + K','Up to K nearest points within radius')],
        default='KNN',update=updateNode)
    k: IntProperty(name='K',default=5,min=1,update=updateNode)
    radius: FloatProperty(name='Radius',default=.1,min=1e-8,update=updateNode)
    batch_size: IntProperty(name='Batch Size',default=65536,min=1,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def update_sockets(self, context):
        self.inputs['Radius'].hide_safe = self.mode != 'HYBRID'

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        self.inputs.new('SvVerticesSocket','Queries').is_mandatory = True
        scalar_socket(self,'K','k')
        scalar_socket(self,'Radius','radius')
        self.outputs.new('SvStringsSocket','Indices')
        self.outputs.new('SvStringsSocket','Distances')
        self.outputs.new('SvVerticesSocket','Positions')
        self.outputs.new('SvStringsSocket','Count')

    def draw_buttons(self,context,layout):
        layout.prop(self,'geometry_mode',expand=True)
        layout.prop(self,'mode',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'batch_size')
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        outputs = [[] for _ in range(4)]
        cache = {}
        for cloud,queries,k,radius in zip(*params):
            ids,dist,pos,count = search_neighbors(cloud,queries,int(k),float(radius),
                self.mode,self.batch_size,cache)
            for out,rows in zip(outputs[:3],(ids,dist,pos)):
                out.append(rows if self.output_numpy else [r.tolist() for r in rows])
            outputs[3].append(count if self.output_numpy else count.tolist())
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudNeighborsNode,))
