"""Correspondence search between point-major feature descriptor arrays."""
import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d


def as_features(values):
    data = np.asarray(values,dtype=np.float64)
    if data.size == 0:
        return np.empty((0, data.shape[1] if data.ndim == 2 else 0))
    if data.ndim != 2 or not data.shape[1] or not np.isfinite(data).all():
        raise ValueError('Features must be a finite point-major two-dimensional array')
    return data


def nearest(data,queries,k):
    search = o3d.core.nns.NearestNeighborSearch(o3d.core.Tensor(data))
    if not search.knn_index():
        raise RuntimeError('Could not build feature index')
    ids,d2 = search.knn_search(o3d.core.Tensor(queries),k)
    return ids.numpy().astype(np.int64), np.sqrt(np.maximum(d2.numpy(),0))


def match_features(source,target,mutual=True,ratio=1.0,max_distance=0.0):
    a,b = as_features(source),as_features(target)
    if not (0 < ratio <= 1) or not np.isfinite(max_distance) or max_distance < 0:
        raise ValueError('Invalid ratio or distance limit')
    empty = (np.empty((0,2),dtype=np.int64),np.empty(0,dtype=np.float64))
    if not len(a) or not len(b):
        return empty
    if a.shape[1] != b.shape[1]:
        raise ValueError('Source and target feature dimensions must match')
    if ratio < 1 and len(b) < 2:
        return empty
    k = 2 if ratio < 1 else 1
    ids,dist = nearest(b,a,k)
    i = np.arange(len(a),dtype=np.int64)
    j = ids[:,0]
    d = dist[:,0]
    valid = np.isfinite(d)
    if ratio < 1:
        # Strict ratio rejects equal candidates, including duplicate zero features.
        valid &= d < ratio*dist[:,1]
    if max_distance > 0:
        valid &= d <= max_distance
    if mutual:
        reverse,_ = nearest(a,b,1)
        valid &= reverse[j,0] == i
    return np.column_stack((i[valid],j[valid])), d[valid]


class SvO3PointCloudFeatureMatchingNode(bpy.types.Node,SverchCustomTreeNode,SvRecursiveNode):
    """Match descriptors such as FPFH and return original point index pairs."""
    bl_idname = 'SvO3PointCloudFeatureMatchingNode'
    bl_label = 'Point Cloud Feature Matching'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    mutual: BoolProperty(name='Mutual',default=True,update=updateNode)
    ratio: FloatProperty(name='Ratio',default=1.,min=.001,max=1.,update=updateNode)
    max_distance: FloatProperty(name='Max Distance',description='0 disables distance limit',
        default=0.,min=0.,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        for name in ('Source Features','Target Features'):
            s = self.inputs.new('SvStringsSocket',name)
            s.nesting_level = 3
            s.is_mandatory = True
        self.outputs.new('SvStringsSocket','Correspondences')
        self.outputs.new('SvStringsSocket','Distances')

    def draw_buttons(self,context,layout):
        layout.prop(self,'mutual')
        layout.prop(self,'ratio')
        layout.prop(self,'max_distance')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        pairs,distances = [],[]
        for source,target in zip(*params):
            p,d = match_features(source,target,self.mutual,self.ratio,self.max_distance)
            pairs.append(p if self.output_numpy else p.tolist())
            distances.append(d if self.output_numpy else d.tolist())
        return pairs,distances

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudFeatureMatchingNode,))
