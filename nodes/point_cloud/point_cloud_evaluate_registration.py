from .point_cloud_icp import (
    bpy, FloatProperty, SverchCustomTreeNode, SvRecursiveNode, updateNode,
    o3d, registration_inputs, metrics_outputs, validate, metrics,
)


class SvO3PointCloudEvaluateRegistrationNode(bpy.types.Node, SverchCustomTreeNode, SvRecursiveNode):
    """Evaluate an existing source-to-target transformation."""
    bl_idname = 'SvO3PointCloudEvaluateRegistrationNode'
    bl_label = 'Point Cloud Evaluate Registration'
    bl_icon = 'OUTLINER_OB_POINTCLOUD'
    sv_dependencies = ['open3d']
    max_distance: FloatProperty(name='Max Distance', default=0.1, min=1e-8, update=updateNode)

    def sv_init(self, context):
        registration_inputs(self)
        metrics_outputs(self)

    def draw_buttons_ext(self, context, layout):
        layout.prop(self, 'list_match')

    def process_data(self, params):
        outputs = [[] for _ in range(3)]
        for source, target, matrix, distance in zip(*params):
            matrix = validate(source, target, matrix, distance)
            result = o3d.pipelines.registration.evaluate_registration(source, target, float(distance), matrix)
            for output, value in zip(outputs, metrics(result)):
                output.append(value)
        return outputs

register, unregister = bpy.utils.register_classes_factory((SvO3PointCloudEvaluateRegistrationNode,))
