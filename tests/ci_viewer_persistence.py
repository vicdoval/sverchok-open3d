"""Save and reopen a real linked viewer graph in separate Blender processes."""
import os
import sys
from pathlib import Path
import bpy
import numpy as np

bpy.ops.preferences.addon_enable(module='sverchok')
bpy.ops.preferences.addon_enable(module='sverchok_open3d')
from sverchok.core.update_system import prepare_input_data

TREE = 'Open3D persistence CI'
FILE = os.environ['OPEN3D_PERSISTENCE_FILE']


def evaluate(tree):
    pending = set(tree.nodes)
    done = set()
    while pending:
        ready = [n for n in pending if all(l.from_node in done for s in n.inputs for l in s.links)]
        assert ready
        for node in ready:
            links = [l for s in node.inputs for l in s.links]
            if links:
                prepare_input_data([l.from_socket for l in links],[l.to_socket for l in links])
            node.process()
            pending.remove(node)
            done.add(node)


def add(tree,kind,name):
    node = tree.nodes.new(kind)
    node.name = name
    return node


def create():
    tree = bpy.data.node_groups.new(TREE,'SverchCustomTreeType')
    tree.use_fake_user = True
    tree.sv_process = False
    grid = add(tree,'SvHomogenousVectorField','Grid')
    grid.xdim__,grid.ydim__,grid.zdim__ = 4,3,2
    grid.randomize_factor = 0
    cloud = add(tree,'SvO3PointCloudInNode','Cloud')
    cloud.normal_method = 'NONE'
    pv = add(tree,'SvO3PointCloudObjectViewerNode','Points')
    pv.object_name = 'Persistence Points'
    tree.links.new(grid.outputs[0],cloud.inputs[0])
    tree.links.new(cloud.outputs[0],pv.inputs[0])
    box = add(tree,'SvBoxNodeMk2','Box')
    box.Size = 2
    tri = add(tree,'SvTriangulateNode','Triangulate')
    mesh = add(tree,'SvO3TriangleMeshInNode','Mesh')
    mv = add(tree,'SvO3TriangleMeshObjectViewerNode','Triangles')
    mv.object_name = 'Persistence Mesh'
    tree.links.new(box.outputs[0],tri.inputs[0])
    tree.links.new(box.outputs[2],tri.inputs[2])
    tree.links.new(tri.outputs[0],mesh.inputs[1])
    tree.links.new(tri.outputs[2],mesh.inputs[4])
    tree.links.new(mesh.outputs[0],mv.inputs[0])
    evaluate(tree)
    material = bpy.data.materials.new('Persistence Material')
    for viewer in (pv,mv):
        obj, = viewer.owned_objects()
        obj.data.materials.append(material)
        obj.location = (1,2,3)
        tree[viewer.name+'_owner'] = viewer.owner
        tree[viewer.name+'_object'] = obj.name
    assert len(pv.owned_objects()[0].data.points)==24
    assert len(mv.owned_objects()[0].data.polygons)==12
    bpy.ops.wm.save_as_mainfile(filepath=FILE)
    assert Path(FILE).is_file()
    print('Viewer persistence fixture saved')


def reopen():
    bpy.ops.wm.open_mainfile(filepath=FILE)
    tree = bpy.data.node_groups[TREE]
    pv,mv = tree.nodes['Points'],tree.nodes['Triangles']
    old = {}
    for viewer in (pv,mv):
        assert viewer.owner == tree[viewer.name+'_owner']
        obj, = viewer.owned_objects()
        assert obj.name == tree[viewer.name+'_object']
        assert obj.data.materials[0].name == 'Persistence Material'
        np.testing.assert_array_equal(obj.location,[1,2,3])
        old[viewer.name] = (obj,obj.data)
    evaluate(tree)
    for viewer in (pv,mv):
        obj, = viewer.owned_objects()
        assert obj == old[viewer.name][0] and obj.data == old[viewer.name][1]
    tree.nodes['Grid'].xdim__ = 5
    tree.nodes['Box'].Size = 3
    evaluate(tree)
    points, = pv.owned_objects()
    triangles, = mv.owned_objects()
    assert points == old['Points'][0] and len(points.data.points)==30
    assert triangles == old['Triangles'][0] and triangles.data == old['Triangles'][1]
    assert len(triangles.data.polygons)==12
    for obj in (points,triangles):
        assert obj.data.materials[0].name=='Persistence Material'
        np.testing.assert_array_equal(obj.location,[1,2,3])
    owner_ids = (pv.owner,mv.owner)
    tree.nodes.remove(pv)
    tree.nodes.remove(mv)
    assert not any(o.get('sv_o3d_pointcloud_owner')==owner_ids[0] or
                   o.get('sv_o3d_triangle_mesh_owner')==owner_ids[1] for o in bpy.data.objects)
    assert points.name in bpy.data.objects and triangles.name in bpy.data.objects
    assert points.data.materials[0].name == triangles.data.materials[0].name == 'Persistence Material'
    print('Viewer persistence: fresh-process reload, update and detach passed')


mode = sys.argv[sys.argv.index('--')+1]
if mode=='save':
    create()
elif mode=='reopen':
    reopen()
else:
    raise ValueError(mode)
