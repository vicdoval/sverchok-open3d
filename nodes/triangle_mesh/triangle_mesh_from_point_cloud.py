
import numpy as np

import bpy
from bpy.props import FloatProperty, EnumProperty, BoolProperty, IntProperty, BoolVectorProperty
from mathutils import Matrix

import sverchok
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, zip_long_repeat, fullList, match_long_repeat
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode

from sverchok_open3d.dependencies import open3d as o3d
from sverchok_open3d.utils.triangle_mesh import triangle_mesh_viewer_map

class SvO3TriangleMeshFromPointCloudNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """
    Triggers: Mesh from Point Cloud
    Tooltip: Mesh from Point Cloud
    """
    bl_idname = 'SvO3TriangleMeshFromPointCloudNode'
    bl_label = 'Triangle Mesh from Point Cloud'
    bl_icon = 'MESH_DATA'
    sv_icon = 'SV_RANDOM_NUM_GEN'
    sv_dependencies = ['open3d']
    
    viewer_map = triangle_mesh_viewer_map
    methods = [
        ('ALPHA', "Alpha Shape", "Alpha Shape", 0),
        ('BALL_PIVOTING', "Ball Pivoting", "Ball Pivoting algorithm (Slow)", 1),
        ('POISSON', "Poisson", "Poisson Reconstruction (Fast)", 2),
    ]
    def update_sockets(self, context):
        # if self.method == 'ALPHA':
        self.inputs['Alpha'].hide_safe = self.method != 'ALPHA'
        self.inputs['Radius'].hide_safe = self.method != 'BALL_PIVOTING'
        self.inputs['Depth'].hide_safe = self.method != 'POISSON'
        self.inputs['Scale'].hide_safe = self.method != 'POISSON'
        self.inputs['Density filter'].hide_safe = self.method != 'POISSON'
        self.inputs['Width'].hide_safe = self.method != 'POISSON' or not self.use_width
        self.inputs['Depth'].hide_safe = self.method != 'POISSON' or self.use_width
        updateNode(self, context)

    use_width: BoolProperty(name='Use Width', default=False, update=update_sockets)
    width_poisson: FloatProperty(name='Width', default=0.1, min=0, update=updateNode)
    linear_fit: BoolProperty(name='Linear Fit', default=False, update=updateNode)

    method: EnumProperty(
        name="Method",
        items=methods,
        default='POISSON',
        update=update_sockets)
    alpha: FloatProperty(
        name="Alpha",
        default=2.0,
        update=updateNode)
    radius: FloatProperty(
        name="Radius",
        default=2.0,
        update=updateNode)
    depth: IntProperty(
        name="Depth",
        default=8,
        update=updateNode)
    scale: FloatProperty(
        name="Scale",
        default=1.1,
        update=updateNode)
    density_filter: FloatProperty(
        name="Min Density",
        default=0,
        update=updateNode)
    clean_faces: BoolProperty(
        name="Clean Doubled Faces",
        default=False,
        update=updateNode)
    n_threads: IntProperty(
        name="Processing Threads",
        description='Number of Processing Threads, -1 to detect automatically',
        default=-1,
        update=updateNode)
    out_np: BoolVectorProperty(
        name="Ouput Numpy",
        description="Output NumPy arrays",
        default=(False, False, False),
        size=3, update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        alpha = self.inputs.new('SvStringsSocket', "Alpha")
        alpha.prop_name = 'alpha'
        alpha.nesting_level = 1
        alpha.pre_processing = 'ONE_ITEM'
        radius = self.inputs.new('SvStringsSocket', "Radius")
        radius.prop_name = 'radius'
        radius.nesting_level = 2
        depth = self.inputs.new('SvStringsSocket', "Depth")
        depth.prop_name = 'depth'
        depth.nesting_level = 1
        depth.pre_processing = 'ONE_ITEM'
        scale = self.inputs.new('SvStringsSocket', "Scale")
        scale.prop_name = 'scale'
        scale.nesting_level = 1
        scale.pre_processing = 'ONE_ITEM'
        density_filter = self.inputs.new('SvStringsSocket', "Density filter")
        density_filter.prop_name = 'density_filter'
        density_filter.pre_processing = 'ONE_ITEM'
        density_filter.nesting_level = 1
        width = self.inputs.new('SvStringsSocket', 'Width')
        width.prop_name = 'width_poisson'
        width.nesting_level = 1
        width.pre_processing = 'ONE_ITEM'
        width.hide_safe = True
        self.inputs['Alpha'].hide_safe = True
        self.inputs['Radius'].hide_safe = True

        self.outputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")
        self.outputs.new('SvStringsSocket', "Density")

    def draw_buttons(self, context, layout):
        layout.prop(self, 'method')
        if self.method == 'POISSON':
            layout.prop(self, 'use_width')
            layout.prop(self, 'linear_fit')

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')
        self.draw_buttons(context, layout)
        layout.prop(self, 'n_threads')

    def rclick_menu(self, context, layout):
        '''right click sv_menu items'''
        layout.prop_menu_enum(self, "method")
        layout.prop_menu_enum(self, "list_match")

    def process_data(self, params):

        omesh, ovals = [], []
        if len(params) == 6:
            params = [*params, [self.width_poisson]*len(params[0])]
        for pcd, alpha, radius, depth, scale, density_filter, width in zip(*params):
            vals = []
            points = np.asarray(pcd.points)
            if not np.isfinite(points).all():
                raise ValueError('Point coordinates must be finite')
            if not len(points):
                omesh.append(o3d.geometry.TriangleMesh())
                ovals.append([])
                continue
            if self.method == 'ALPHA':
                if not np.isfinite(alpha) or alpha <= 0:
                    raise ValueError('Alpha must be finite and positive')
                if len(points)<4:
                    raise ValueError('Alpha Shape requires at least four points')
                mesh = o3d.geometry.TriangleMesh.create_from_point_cloud_alpha_shape(pcd,float(alpha))
            else:
                if len(points)<3:
                    raise ValueError('Surface reconstruction requires at least three points')
                # Estimation is mutating. Never alter another branch's input.
                if not pcd.has_normals():
                    pcd = o3d.geometry.PointCloud(pcd)
                    pcd.estimate_normals()
                normals = np.asarray(pcd.normals)
                lengths = np.linalg.norm(normals,axis=1)
                if not np.isfinite(lengths).all() or np.any(lengths==0):
                    raise ValueError('Reconstruction requires finite nonzero normals')
                if self.method == 'BALL_PIVOTING':
                    radii = np.asarray(radius,dtype=float).reshape(-1)
                    if not len(radii) or not np.isfinite(radii).all() or np.any(radii <= 0):
                        raise ValueError('Radii must be finite and positive')
                    radi = o3d.utility.DoubleVector(np.unique(radii).tolist())
                    mesh = o3d.geometry.TriangleMesh.create_from_point_cloud_ball_pivoting(pcd,radi)
                else:
                    if not self.use_width and (not np.isfinite(depth) or depth < 2 or depth != int(depth)):
                        raise ValueError('Poisson Depth must be an integer >= 2')
                    if not np.isfinite(scale) or scale <= 0:
                        raise ValueError('Poisson Scale must be finite and positive')
                    if not np.isfinite(density_filter) or density_filter < 0:
                        raise ValueError('Min Density must be finite and nonnegative')
                    if self.n_threads != -1 and self.n_threads < 1:
                        raise ValueError('Processing Threads must be -1 or positive')
                    if self.use_width and (not np.isfinite(width) or width <= 0):
                        raise ValueError('Poisson Width must be finite and positive')
                    # Open3D documents width as ignored when depth is specified.
                    mesh, vals = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
                        pcd,depth=0 if self.use_width else int(depth),
                        width=float(width) if self.use_width else 0.0,scale=float(scale),
                        linear_fit=self.linear_fit,n_threads=self.n_threads)
                    vals = np.asarray(vals).copy()
                    if density_filter > 0:
                        mask = vals < density_filter
                        mesh.remove_vertices_by_mask(mask)
                        vals = vals[~mask]
                    if len(vals)!=len(mesh.vertices):
                        raise RuntimeError('Density values must match reconstructed vertices')
                    vals = vals.tolist()

            omesh.append(mesh)
            ovals.append(vals)

        return omesh, ovals



def register():
    bpy.utils.register_class(SvO3TriangleMeshFromPointCloudNode)

def unregister():
    bpy.utils.unregister_class(SvO3TriangleMeshFromPointCloudNode)
