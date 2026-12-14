"""Assert viewer toolbar grouping and avoid duplicated visibility controls."""
import bpy

class Layout:
    def __init__(self):
        self.items=[]
        self.enabled=True

    def row(self,align=False):
        child=Layout()
        self.items.append(('row',align,child))
        return child

    def prop(self,node,name,**kwargs):
        self.items.append(('prop',name,kwargs))

    def operator(self,*args,**kwargs):
        from types import SimpleNamespace
        return SimpleNamespace()

    def label(self,**kwargs):
        pass

def groups(layout):
    kind,align,row=layout.items[0]
    assert kind=='row' and not align
    result=[]
    for kind,align,group in row.items:
        assert kind=='row' and align
        result.append([p[1] for p in group.items if p[0]=='prop'])
    return result

def props(layout):
    for kind,name,value in layout.items:
        if kind=='prop':
            yield name
        elif kind=='row':
            yield from props(value)

tree=bpy.data.node_groups.new('Draw toolbar CI','SverchCustomTreeType')
tree.sv_process=False
try:
    mesh=tree.nodes.new('SvO3TriangleMeshDrawViewerNode')
    mesh.show_verts=mesh.show_edges=mesh.show_faces=True
    layout=Layout()
    mesh.draw_buttons(bpy.context,layout)
    assert groups(layout)==[['activate'],['shade_mode'],['xray']]
    assert not {'show_verts','show_edges','show_faces'}.intersection(props(layout))
    for socket,name in zip(mesh.inputs[1:],('show_verts','show_edges','show_faces')):
        layout=Layout()
        mesh.draw_color_socket(socket,bpy.context,layout)
        assert list(props(layout)).count(name)==1
    point=tree.nodes.new('SvO3PointCloudDrawViewerNode')
    point.show_normals=True
    layout=Layout()
    point.draw_buttons(bpy.context,layout)
    assert groups(layout)==[['activate'],['show_points','show_normals']]
    assert not hasattr(point,'xray') and not point.create_config().xray
    layout=Layout()
    point.draw_color_socket(point.inputs[1],bpy.context,layout)
    assert 'show_points' not in list(props(layout))
finally:
    bpy.data.node_groups.remove(tree)
print('Draw viewer toolbar groups and single visibility controls passed')
