"""Local covariance descriptors of point cloud neighborhoods."""
import bpy
import numpy as np
from bpy.props import IntProperty, BoolProperty, EnumProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .point_cloud_distance import scalar_socket
from sverchok_open3d.utils.point_cloud_index import resolve_index, update_index_input


def local_features(cloud, k, batch_size):
    """Population covariance PCA, descending eigenvalues, per source point."""
    index = resolve_index(cloud,{})
    points = index.points
    if not np.isfinite(points).all():
        raise ValueError('Point coordinates must be finite')
    if k < 3 or batch_size < 1:
        raise ValueError('K must be at least three and Batch Size positive')
    n = len(points)
    k = min(k,n)
    valid = np.zeros(n,dtype=bool)
    eigenvalues = np.zeros((n,3),dtype=float)
    normals = np.zeros((n,3),dtype=float)
    descriptors = np.zeros((n,5),dtype=float)
    if k < 3:
        return (valid,eigenvalues,normals,*descriptors.T)
    search = index.search()
    step = max(1,min(batch_size,500000//k))
    for start in range(0,n,step):
        end = min(start+step,n)
        ids,_ = search.knn_search(o3d.core.Tensor(points[start:end]),k)
        local = points[ids.numpy()] - points[start:end,None,:]
        local -= local.mean(axis=1,keepdims=True)
        cov = np.matmul(local.transpose(0,2,1),local)/k
        values,vectors = np.linalg.eigh(cov)
        values = np.maximum(values[:,::-1],0)
        eigenvalues[start:end] = values
        a,b,c = values.T
        nonzero = a > 0
        # A normal is meaningful only if the smallest eigenvalue is isolated.
        good = nonzero & ((b-c) > a*1e-10)
        valid[start:end] = good
        normal = vectors[:,:,0]
        if index.normals is not None:
            reference = index.normals[start:end]
            flip = np.einsum('ij,ij->i',normal,reference) < 0
        else:
            major = np.argmax(np.abs(normal),axis=1)
            flip = normal[np.arange(len(normal)),major] < 0
        normal[flip] *= -1
        normal[~good] = 0
        normals[start:end] = normal
        desc = descriptors[start:end]
        desc[nonzero,0] = (a[nonzero]-b[nonzero])/a[nonzero]
        desc[nonzero,1] = (b[nonzero]-c[nonzero])/a[nonzero]
        desc[nonzero,2] = c[nonzero]/a[nonzero]
        desc[nonzero,3] = c[nonzero]/(a[nonzero]+b[nonzero]+c[nonzero])
        # RMS distance to the locally fitted plane through neighborhood centroid.
        desc[:,4] = np.sqrt(c)
    return (valid,eigenvalues,normals,*descriptors.T)


class SvO3PointCloudLocalFeaturesNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Local PCA descriptors using K nearest points including the query point."""
    bl_idname = 'SvO3PointCloudLocalFeaturesNode'
    bl_label = 'Point Cloud Local Features'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    geometry_mode: EnumProperty(name='Geometry',items=[
        ('CLOUD','Cloud','Build index from point cloud'),
        ('INDEX','Index','Reuse spatial index')],
        default='CLOUD',update=update_index_input)
    k: IntProperty(name='K',default=30,min=3,update=updateNode)
    batch_size: IntProperty(name='Batch Size',default=8192,min=1,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        scalar_socket(self,'K','k')
        for kind,name in [
            ('SvStringsSocket','Normal Valid'),('SvVerticesSocket','Eigenvalues'),
            ('SvVerticesSocket','Normals'),('SvStringsSocket','Linearity'),
            ('SvStringsSocket','Planarity'),('SvStringsSocket','Scattering'),
            ('SvStringsSocket','Surface Variation'),('SvStringsSocket','Roughness')]:
            self.outputs.new(kind,name)

    def draw_buttons(self,context,layout):
        layout.prop(self,'geometry_mode',expand=True)

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'batch_size')
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        outputs = [[] for _ in range(8)]
        cache = {}
        for cloud,k in zip(*params):
            key = (id(cloud),int(k))
            if key not in cache:
                cache[key] = local_features(cloud,int(k),self.batch_size)
            for out,value in zip(outputs,cache[key]):
                out.append(value if self.output_numpy else value.tolist())
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudLocalFeaturesNode,))
