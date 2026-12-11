"""Estimate a rigid source-to-target transform from explicit correspondence pairs."""
import bpy
import numpy as np
from mathutils import Matrix
from bpy.props import EnumProperty, FloatProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .point_cloud_distance import scalar_socket


def rigid_fit(a,b):
    """Least-squares proper rigid transform, rejecting collinear samples."""
    ca,cb = a.mean(axis=0),b.mean(axis=0)
    x,y = a-ca,b-cb
    u,s,vt = np.linalg.svd(x.T @ y)
    if s[0] <= 0 or s[1] <= s[0]*1e-12:
        raise ValueError('Correspondences must span at least two independent directions')
    correction = np.eye(3)
    if np.linalg.det(vt.T @ u.T) < 0:
        correction[2,2] = -1
    r = vt.T @ correction @ u.T
    matrix = np.eye(4)
    matrix[:3,:3] = r
    matrix[:3,3] = cb-r@ca
    return matrix


def residuals(a,b,matrix):
    return np.linalg.norm(a@matrix[:3,:3].T+matrix[:3,3]-b,axis=1)


def register_pairs(source,target,pairs,method,threshold,iterations,seed):
    a,b = np.asarray(source.points),np.asarray(target.points)
    pairs = np.asarray(pairs)
    if pairs.ndim != 2 or pairs.shape[1] != 2 or len(pairs) < 3:
        raise ValueError('At least three source/target index pairs are required')
    if not np.issubdtype(pairs.dtype,np.integer):
        if not np.isfinite(pairs).all() or not np.equal(pairs,np.floor(pairs)).all():
            raise ValueError('Correspondence indices must be integers')
    if np.any(pairs<0) or np.any(pairs[:,0]>=len(a)) or np.any(pairs[:,1]>=len(b)):
        raise ValueError('Correspondence index out of bounds')
    pairs = pairs.astype(np.int64)
    if len(np.unique(pairs,axis=0))!=len(pairs):
        raise ValueError('Duplicate correspondence pairs are not supported')
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Point coordinates must be finite')
    if not np.isfinite(threshold) or threshold<=0 or iterations<1:
        raise ValueError('Threshold and iterations must be positive')
    x,y = a[pairs[:,0]],b[pairs[:,1]]
    if method == 'LEAST_SQUARES':
        matrix = rigid_fit(x,y)
    else:
        rng = np.random.default_rng(seed)
        best = None
        best_score = (-1,-np.inf)
        for _ in range(iterations):
            ids = rng.choice(len(pairs),3,replace=False)
            try:
                candidate = rigid_fit(x[ids],y[ids])
            except ValueError:
                continue
            err = residuals(x,y,candidate)
            mask = err<=threshold
            score = (int(mask.sum()),-float(np.sum(err[mask]**2)))
            if score>best_score and score[0]>=3:
                best,best_score = mask,score
                if score[0]==len(pairs):
                    break
        if best is None:
            raise ValueError('RANSAC found no nondegenerate consensus')
        matrix = rigid_fit(x[best],y[best])
    err = residuals(x,y,matrix)
    mask = err<=threshold
    if method == 'RANSAC' and mask.sum()<3:
        raise ValueError('Refitted RANSAC consensus has fewer than three inliers')
    rmse = float(np.sqrt(np.mean(err[mask]**2))) if mask.any() else float('nan')
    aligned = o3d.geometry.PointCloud(source)
    aligned.transform(matrix)
    return matrix,aligned,pairs[mask],err,mask,float(mask.mean()),rmse


class SvO3PointCloudCorrespondenceRegistrationNode(bpy.types.Node,SverchCustomTreeNode,SvRecursiveNode):
    """Rigid registration from supplied point index correspondences."""
    bl_idname = 'SvO3PointCloudCorrespondenceRegistrationNode'
    bl_label = 'Point Cloud Correspondence Registration'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    method: EnumProperty(items=[
        ('LEAST_SQUARES','Least Squares','Fit all supplied correspondences'),
        ('RANSAC','RANSAC','Robust consensus from three-pair samples')],
        default='RANSAC',update=updateNode)
    threshold: FloatProperty(name='Inlier Distance',default=.1,min=1e-8,update=updateNode)
    iterations: IntProperty(name='Iterations',default=1000,min=1,update=updateNode)
    seed: IntProperty(name='Seed',default=0,min=0,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        for name in ('Source','Target'):
            self.inputs.new('SvO3PointCloudSocket',name).is_mandatory = True
        s = self.inputs.new('SvStringsSocket','Correspondences')
        s.nesting_level = 3
        s.is_mandatory = True
        scalar_socket(self,'Inlier Distance','threshold')
        self.outputs.new('SvMatrixSocket','Matrix')
        self.outputs.new('SvO3PointCloudSocket','Aligned Source')
        for name in ('Inlier Pairs','Residuals','Inlier Mask','Inlier Fraction','Inlier RMSE'):
            self.outputs.new('SvStringsSocket',name)

    def draw_buttons(self,context,layout):
        layout.prop(self,'method',text='')
        if self.method == 'RANSAC':
            layout.prop(self,'iterations')
            layout.prop(self,'seed')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        outputs = [[] for _ in range(7)]
        for source,target,pairs,threshold in zip(*params):
            m,aligned,ids,err,mask,fraction,rmse = register_pairs(source,target,pairs,self.method,float(threshold),self.iterations,self.seed)
            row = [Matrix(m.tolist()),aligned,ids,err,mask,fraction,rmse]
            if not self.output_numpy:
                row[2:5] = [v.tolist() for v in row[2:5]]
            for out,value in zip(outputs,row):
                out.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudCorrespondenceRegistrationNode,))
