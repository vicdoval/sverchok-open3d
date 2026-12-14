"""Orient existing point cloud normals without modifying the source."""
import bpy
import numpy as np
from bpy.props import EnumProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode
from sverchok_open3d.dependencies import open3d as o3d
from .point_cloud_distance import scalar_socket


def orient_normals(cloud, mode, reference, k):
    result = o3d.geometry.PointCloud(cloud)
    points = np.asarray(result.points)
    if not len(points):
        return result
    if not result.has_normals():
        raise ValueError('Calculate point cloud normals before orienting them')
    normals = np.asarray(result.normals)
    lengths = np.linalg.norm(normals,axis=1)
    if not np.isfinite(points).all() or not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError('Points and nonzero normals must be finite')
    if mode == 'CONSISTENT':
        k = min(int(k),len(points)-1)
        if k < 3 or len(points) < 4:
            raise ValueError('Consistent orientation requires at least four points and K >= 3')
        result.orient_normals_consistent_tangent_plane(k)
    else:
        reference = np.asarray(reference,dtype=float).reshape(3)
        if not np.isfinite(reference).all():
            raise ValueError('Reference must be finite')
        if mode == 'DIRECTION':
            length = np.linalg.norm(reference)
            if not np.isfinite(length) or length == 0:
                raise ValueError('Reference direction must be nonzero')
            # Flip only; preserve normal magnitudes.
            flip = normals @ (reference/length) < 0
        else:
            flip = np.einsum('ij,ij->i',normals,reference-points) < 0
        normals[flip] *= -1
    return result


class SvO3PointCloudOrientNormalsNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Orient existing normals towards a direction, viewpoint or consistent tangent plane."""
    bl_idname = 'SvO3PointCloudOrientNormalsNode'
    bl_label = 'Point Cloud Orient Normals'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    mode: EnumProperty(items=[
        ('DIRECTION','Direction','Align with a reference vector'),
        ('VIEWPOINT','Viewpoint','Face a reference point'),
        ('CONSISTENT','Consistent','Propagate orientation across neighboring points')],
        default='DIRECTION',update=updateNode)
    k: IntProperty(name='K',default=30,min=3,update=updateNode)
    output_numpy: BoolProperty(name='Output NumPy',default=False,update=updateNode)

    def sv_init(self,context):
        self.inputs.new('SvO3PointCloudSocket','O3D Point Cloud').is_mandatory = True
        ref = self.inputs.new('SvVerticesSocket','Reference')
        ref.use_prop = True
        ref.default_property = (0,0,1)
        ref.nesting_level = 2
        ref.pre_processing = 'ONE_ITEM'
        scalar_socket(self,'K','k')
        self.outputs.new('SvO3PointCloudSocket','O3D Point Cloud')
        self.outputs.new('SvVerticesSocket','Normals')

    def draw_buttons(self,context,layout):
        layout.prop(self,'mode',text='')

    def draw_buttons_ext(self,context,layout):
        layout.prop(self,'output_numpy')
        layout.prop(self,'list_match')

    def process_data(self,params):
        clouds,normals = [],[]
        for cloud,ref,k in zip(*params):
            result = orient_normals(cloud,self.mode,ref,k)
            clouds.append(result)
            data = np.asarray(result.normals).copy()
            normals.append(data if self.output_numpy else data.tolist())
        return clouds,normals

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudOrientNormalsNode,))
