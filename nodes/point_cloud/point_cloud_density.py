"""Local K-neighbor density estimates using a shared spatial index."""
import bpy
import numpy as np
from bpy.props import EnumProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.point_cloud_index import resolve_index, update_index_input
from .point_cloud_distance import scalar_socket


def point_density(index,k,dimension,batch_size):
    if k < 1 or batch_size < 1 or dimension not in (2,3):
        raise ValueError('K and Batch Size must be positive; dimension must be 2 or 3')
    points = index.points
    n = len(points)
    effective = min(k,max(0,n-1))
    radii = np.full(n,np.nan)
    density = np.full(n,np.nan)
    valid = np.zeros(n,dtype=bool)
    counts = np.full(n,effective,dtype=np.int64)
    if not effective:
        return density,radii,counts,valid
    search = index.search()
    step = max(1,min(batch_size,500000//(effective+1)))
    for start in range(0,n,step):
        end = min(start+step,n)
        ids,d2 = search.knn_search(o3d.core.Tensor(points[start:end]),effective+1)
        ids,d2 = ids.numpy(),d2.numpy()
        # Exclude exactly the source point, not other coincident points.
        d2[ids == np.arange(start,end)[:,None]] = np.inf
        kth = np.partition(d2,effective-1,axis=1)[:,effective-1]
        radius = np.sqrt(np.maximum(kth,0))
        radii[start:end] = radius
        with np.errstate(over='ignore',under='ignore',divide='ignore',invalid='ignore'):
            measure = np.pi*radius**2 if dimension == 2 else (4*np.pi/3)*radius**3
            value = effective/measure
        good = (radius > 0) & np.isfinite(radius) & np.isfinite(value) & (value > 0)
        valid[start:end] = good
        density[start:end] = np.where(good,value,np.nan)
    return density,radii,counts,valid


class SvO3PointCloudDensityNode(bpy.types.Node,SverchCustomTreeNode,SvRecursiveNode):
    """Estimate local surface or volume density from the Kth non-self neighbor."""
    bl_idname = 'SvO3PointCloudDensityNode'
    bl_label = 'Point Cloud Density'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry',items=[
        ('CLOUD','Cloud','Build index from point cloud'),
        ('INDEX','Index','Reuse spatial index')],
        default='CLOUD',update=update_index_input)
    dimension: EnumProperty(name='Density',items=[
        ('2','Surface','Points per square scene unit'),
        ('3','Volume','Points per cubic scene unit')],
        default='2',update=updateNode)
    k: IntProperty(name='K',default=16,min=1,update=updateNode)
    batch_size: IntProperty(name='Batch Size',default=8192,min=1,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        scalar_socket(self,'K','k')
        for name in ('Density','Radius','Count','Valid'):
            self.outputs.new('SvStringsSocket',name)

    def draw_buttons(self,context,layout):
        layout.prop(self,'geometry_mode',expand=True)
        layout.prop(self,'dimension',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'batch_size')
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        outputs = [[] for _ in range(4)]
        indices,results = {},{}
        for cloud,k in zip(*params):
            index = resolve_index(cloud,indices)
            key = (id(index),int(k))
            if key not in results:
                results[key] = point_density(index,int(k),int(self.dimension),self.batch_size)
            for out,value in zip(outputs,results[key]):
                out.append(value if self.output_numpy else value.tolist())
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudDensityNode,))
