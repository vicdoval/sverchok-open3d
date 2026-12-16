from pathlib import Path

import bpy
from bpy.props import EnumProperty, BoolProperty, StringProperty
from sverchok.node_tree import SverchCustomTreeNode
from sverchok.data_structure import updateNode
from sverchok_open3d.dependencies import open3d as o3d

class SvO3ExportOperator(bpy.types.Operator):

    bl_idname = "node.sv_export_open3d"
    bl_label = "Open3d Export"
    bl_options = {'INTERNAL', 'REGISTER'}
    sv_dependencies = ['open3d']

    node_name : StringProperty()
    tree_name: StringProperty()

    idtree: StringProperty(default='')
    idname: StringProperty(default='')

    def execute(self, context):
        # wrapper_tracked_ui_draw_op supplies these names. Keep the legacy
        # properties as fallback for scripts calling the operator directly.
        tree = bpy.data.node_groups.get(self.tree_name or self.idtree)
        node = tree.nodes.get(self.node_name or self.idname) if tree is not None else None
        if node is None or node.bl_idname != 'SvO3ExportNode':
            self.report({'WARNING'}, 'Open3D Export node not found')
            return {'CANCELLED'}

        try:
            count = node.export_files()
        except (ValueError, OSError, RuntimeError, TypeError) as exc:
            self.report({'WARNING'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, f'Exported {count} object(s)')
        return {'FINISHED'}


class SvO3ExportNode(bpy.types.Node, SverchCustomTreeNode):
    """
    Triggers: Point Cloud or TriangleMesh
    Tooltip: Export file Point Cloud or TriangleMesh
    """
    bl_idname = 'SvO3ExportNode'
    bl_label = 'Open3D Export'
    bl_icon = 'EXPORT'
    sv_dependencies = ['open3d']

    export_types = [
        ('triangle_mesh', "Triangle Mesh", "Triangle Mesh", 0),
        ('point_cloud', "Point Cloud", "Point Cloud", 1),
    ]
    def update_sockets(self, context):
        if 'O3D Point Cloud' in self.inputs:
            self.inputs['O3D Point Cloud'].hide_safe = self.export_type == 'triangle_mesh'
        if 'O3D Triangle Mesh' in self.inputs:
            self.inputs['O3D Triangle Mesh'].hide_safe = self.export_type == 'point_cloud'
    export_type: EnumProperty(
        name="Export",
        items=export_types,
        default='triangle_mesh',
        update=update_sockets)

    write_ascii: BoolProperty(
        name="Write ASCII",
        description="Write human-readable text instead of binary data where supported; binary PLY is usually smaller and faster",
        default=False,
        update=updateNode)
    compressed: BoolProperty(
        name="Compressed",
        default=True,
        update=updateNode)
    print_progress: BoolProperty(
        name="Print Progress in console",
        default=False,
        update=updateNode)

    write_vertex_normals: BoolProperty(
        name='Write Vertex Normals',
        default=True,
        description= 'Set to False to not write any vertex normals, even if present on the mesh',
        update=updateNode)
    write_vertex_colors: BoolProperty(
        name='Write Vertex Colors',
        default=True,
        description= 'Set to False to not write any vertex colors, even if present on the mesh',
        update=updateNode)
    write_triangle_uvs: BoolProperty(
        name='Write Triangle UVs',
        default=True,
        description= 'Set to False to not write any triangle uvs, even if present on the mesh. For obj format, mtl file is saved only when True is set',
        update=updateNode)

    base_name: StringProperty(
        name="Base Name",
        description="Name of file",
        )

    def sv_init(self, context):
        self.inputs.new('SvFilePathSocket', "Folder Path")
        self.inputs.new('SvO3PointCloudSocket', 'O3D Point Cloud').hide_safe = True
        self.inputs.new('SvO3TriangleMeshSocket', "O3D Triangle Mesh")

    def draw_buttons(self, context, layout):
        layout.prop(self, 'export_type')
        layout.prop(self, 'write_ascii')
        layout.prop(self, 'compressed')
        if self.export_type == 'triangle_mesh':
            layout.prop(self, 'write_vertex_normals')
            layout.prop(self, 'write_vertex_colors')
            layout.prop(self, 'write_triangle_uvs')

        layout.prop(self, 'print_progress')
        layout.prop(self, "base_name")
        self.wrapper_tracked_ui_draw_op(layout, SvO3ExportOperator.bl_idname, icon='EXPORT', text="EXPORT")

    def export_files(self):
        folder_socket = self.inputs['Folder Path']
        if not folder_socket.is_linked:
            raise ValueError('Folder path is not specified')
        folders = folder_socket.sv_get(deepcopy=False, default=[])
        if not folders or not folders[0] or not isinstance(folders[0][0], str) or not folders[0][0].strip():
            raise ValueError('Folder path is empty')
        folder = Path(bpy.path.abspath(folders[0][0])).expanduser()
        if not folder.is_dir():
            raise ValueError(f'Export folder does not exist: {folder}')

        is_cloud = self.export_type == 'point_cloud'
        socket = self.inputs['O3D Point Cloud' if is_cloud else 'O3D Triangle Mesh']
        if not socket.is_linked:
            raise ValueError(f'{socket.name} to be exported is not specified')
        data = socket.sv_get(deepcopy=False, default=[])
        objects = socket.do_flatten(data) if data else []
        if not objects:
            raise ValueError('No geometry to export')

        base_name = self.base_name or ('sv_point_cloud' if is_cloud else 'sv_triangle_mesh')
        if base_name in ('.', '..') or '/' in base_name or chr(92) in base_name:
            raise ValueError('Base Name must be a filename, not a path')
        suffix = '.ply' if is_cloud else '.obj'
        writer = o3d.io.write_point_cloud if is_cloud else o3d.io.write_triangle_mesh
        options = dict(write_ascii=self.write_ascii, compressed=self.compressed,
                       print_progress=self.print_progress)
        if not is_cloud:
            options.update(write_vertex_normals=self.write_vertex_normals,
                           write_vertex_colors=self.write_vertex_colors,
                           write_triangle_uvs=self.write_triangle_uvs)
        for i, obj in enumerate(objects):
            file_path = folder / f'{base_name}_{i:05d}{suffix}'
            try:
                written = writer(str(file_path), obj, **options)
            except (RuntimeError, OSError) as exc:
                raise RuntimeError(f'Export failed after {i} successful object(s): {file_path}: {exc}') from exc
            if not written:
                raise RuntimeError(f'Export failed after {i} successful object(s): {file_path}')
        return len(objects)

    def process(self):
        pass

def register():
    bpy.utils.register_class(SvO3ExportOperator)
    bpy.utils.register_class(SvO3ExportNode)

def unregister():
    bpy.utils.unregister_class(SvO3ExportNode)
    bpy.utils.unregister_class(SvO3ExportOperator)
