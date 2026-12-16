"""Fast Point Feature Histograms for Open3D point clouds."""
import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .point_cloud_distance import scalar_socket


def compute_fpfh(cloud, mode, k, radius):
    if k < 2:
        raise ValueError('K must be at least two')
    if mode == 'HYBRID' and (not np.isfinite(radius) or radius <= 0):
        raise ValueError('Radius must be positive and finite')
    n = len(cloud.points)
    if not n:
        return np.empty((0,33),dtype=np.float64)
    if not cloud.has_normals():
        raise ValueError('FPFH requires point cloud normals')
    points = np.asarray(cloud.points)
    normals = np.asarray(cloud.normals)
    lengths = np.linalg.norm(normals,axis=1)
    if not np.isfinite(points).all() or not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError('FPFH requires finite coordinates and nonzero finite normals')
    # Open3D expects unit normals. Copy only if normalization is necessary.
    if not np.allclose(lengths,1.,rtol=1e-10,atol=1e-12):
        cloud = o3d.geometry.PointCloud(cloud)
        cloud.normalize_normals()
    k = min(k,n)
    if k < 2:
        return np.zeros((n,33),dtype=np.float64)
    param = (o3d.geometry.KDTreeSearchParamHybrid(radius=radius,max_nn=k)
             if mode == 'HYBRID' else o3d.geometry.KDTreeSearchParamKNN(knn=k))
    feature = o3d.pipelines.registration.compute_fpfh_feature(cloud,param)
    # Legacy Feature storage is dimension x point. Return point-major independent data.
    return np.array(feature.data.T,dtype=np.float64,order='C',copy=True)


class SvO3PointCloudFPFHNode(bpy.types.Node,SverchCustomTreeNode,SvRecursiveNode):
    """Compute one 33-component Fast Point Feature Histogram per source point."""
    bl_idname = 'SvO3PointCloudFPFHNode'
    bl_label = 'Point Cloud FPFH'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    def update_sockets(self,context):
        self.inputs['Radius'].hide_safe = self.mode != 'HYBRID'
        updateNode(self,context)

    mode: EnumProperty(items=[
        ('KNN','K Nearest','K nearest points'),
        ('HYBRID','Radius + K','At most K points within radius')],
        default='HYBRID',update=update_sockets)
    k: IntProperty(name='K',default=100,min=2,update=updateNode)
    radius: FloatProperty(name='Radius',default=.5,min=1e-8,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        scalar_socket(self,'K','k')
        scalar_socket(self,'Radius','radius')
        self.outputs.new('SvStringsSocket','Features')

    def draw_buttons(self,context,layout):
        layout.prop(self,'mode',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        cache = {}
        result = []
        for cloud,k,radius in zip(*params):
            key = (id(cloud),int(k),float(radius) if self.mode == 'HYBRID' else None)
            if key not in cache:
                cache[key] = compute_fpfh(cloud,self.mode,int(k),float(radius))
            data = cache[key]
            result.append(data if self.output_numpy else data.tolist())
        return result

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudFPFHNode,))
