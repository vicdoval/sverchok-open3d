import bpy
import numpy as np
from mathutils import Matrix
from bpy.props import FloatProperty, IntProperty, BoolProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode, ensure_min_nesting
from sverchok.utils.nodes_mixins.recursive_nodes import SvRecursiveNode, DEFAULT_TYPES, one_item_list
from sverchok.utils.sv_itertools import process_matched
from sverchok_open3d.utils.plane_segmentation import extract_planes


def scalar_socket(node, name, prop):
    socket = node.inputs.new('SvStringsSocket', name)
    socket.prop_name = prop
    socket.nesting_level = 1
    socket.pre_processing = 'ONE_ITEM'


def plane_matrix(model, cloud):
    """Rigid local XY plane at the projected centroid of its inlier samples."""
    z = np.asarray(model[:3], dtype=np.float64)
    center = np.asarray(cloud.points).mean(axis=0)
    origin = center - (float(z @ center) + model[3]) * z
    # Stable in-plane orientation: project the least parallel world axis.
    ref = np.eye(3)[np.argmin(np.abs(z))]
    x = ref - float(ref @ z)*z
    x /= np.linalg.norm(x)
    y = np.cross(z,x)
    matrix = np.eye(4)
    matrix[:3,:3] = np.column_stack((x,y,z))
    matrix[:3,3] = origin
    return Matrix(matrix.tolist())


def flatten_planes(models, indices, inliers, matrices):
    """Flatten the four parallel plane trees without flattening coefficients/indices."""
    result = ([],[],[],[])
    def visit(m,i,c,t):
        if isinstance(t, Matrix):
            for target, value in zip(result,(m,i,c,t)):
                target.append(value)
        else:
            for a,b,d,e in zip(m,i,c,t):
                visit(a,b,d,e)
    visit(models,indices,inliers,matrices)
    return result


class SvO3PointCloudSegmentPlaneNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Extract one or more dominant planes using reproducible RANSAC."""
    bl_idname = 'SvO3PointCloudSegmentPlaneNode'
    bl_label = 'Point Cloud Segment Plane'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    threshold: FloatProperty(name='Threshold', default=0.01, min=0.000001,
        description='Maximum orthogonal distance to a plane in scene units', update=updateNode)
    iterations: IntProperty(name='Iterations', default=1000, min=1,
        description='RANSAC hypotheses per extracted plane', update=updateNode)
    seed: IntProperty(name='Seed', default=0, min=0,
        description='Local random seed; identical inputs reproduce the same hypotheses', update=updateNode)
    max_planes: IntProperty(name='Max Planes', default=1, min=1,
        description='Maximum planes per input cloud', update=updateNode)
    min_points: IntProperty(name='Min Points', default=3, min=3,
        description='Minimum accepted inliers per plane; increase to ignore small accidental planes', update=updateNode)

    flatten: BoolProperty(name='Flatten', default=False,
        description='Return one flat list of detected planes, index lists, inlier clouds and matrices', update=updateNode)

    def sv_init(self, context):
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').is_mandatory = True
        scalar_socket(self, 'Threshold', 'threshold')
        scalar_socket(self, 'Iterations', 'iterations')
        scalar_socket(self, 'Seed', 'seed')
        scalar_socket(self, 'Max Planes', 'max_planes')
        scalar_socket(self, 'Min Points', 'min_points')
        self.outputs.new('SvStringsSocket', 'Plane')
        self.outputs.new('SvStringsSocket', 'Indices')
        self.outputs.new('SvO3PointCloudSocket', 'Plane Inliers')
        self.outputs.new('SvO3PointCloudSocket', 'Outliers')
        self.outputs.new('SvMatrixSocket', 'Matrix')

    def draw_buttons(self, context, layout):
        layout.prop(self, 'flatten')

    def process_data(self, params):
        models, indices, inliers, outliers, matrices = [], [], [], [], []
        for cloud, threshold, iterations, seed, max_planes, min_points in zip(*params):
            planes, ids, segments, residual = extract_planes(
                cloud,threshold,iterations,seed,max_planes,min_points)
            transforms = [plane_matrix(p,c) for p,c in zip(planes,segments)]
            if self.flatten:
                models.extend(planes)
                indices.extend(ids)
                inliers.extend(segments)
                matrices.extend(transforms)
            else:
                models.append(planes)
                indices.append(ids)
                inliers.append(segments)
                matrices.append(transforms)
            outliers.append(residual)
        return models, indices, inliers, outliers, matrices

    def process(self):
        if not self.inputs[0].is_linked or not any(s.is_linked for s in self.outputs):
            return
        params, nesting = [], []
        for socket in self.inputs:
            level = socket.nesting_level
            data = socket.sv_get(deepcopy=False, default=DEFAULT_TYPES[socket.default_mode])
            data = (one_item_list(ensure_min_nesting(data,2))
                    if socket.pre_processing == 'ONE_ITEM' else ensure_min_nesting(data,level))
            params.append(data)
            nesting.append(level)
        models, indices, inliers, outliers, matrices = process_matched(
            params,self.process_data,self.list_match,nesting,5)
        if self.flatten:
            # Recursive matching can introduce additional input grouping.
            models,indices,inliers,matrices = flatten_planes(models,indices,inliers,matrices)
        for socket, data in zip(self.outputs,(models,indices,inliers,outliers,matrices)):
            if socket.is_linked:
                socket.sv_set(data)


register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudSegmentPlaneNode,))
