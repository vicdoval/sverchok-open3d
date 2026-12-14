"""Run the actual Viewer Draw+ callback with a fake GPU in headless CI."""
from types import SimpleNamespace
import numpy as np
from unittest.mock import patch, MagicMock
from sverchok.nodes.viz import viewer_draw_mk5 as vd
from sverchok_open3d.utils import draw_viewer as dv

class Shader:
    def __init__(self): self.tinted=False
    def bind(self): pass
    def uniform_float(self,*args): pass
    def uniform_int(self,*args): pass
    def uniform_bool(self,name,value):
        if name=='tintBackFaces': self.tinted=True

class Batch:
    def draw(self,shader): pass

ctx=SimpleNamespace(region_data=SimpleNamespace(perspective_matrix=None),
    region=SimpleNamespace(width=800,height=600),
    space_data=SimpleNamespace(overlay=SimpleNamespace(show_overlays=True)))
g=dv.geometry()
assert g.instances is None and g.instance_texture is None
g.faces=SimpleNamespace(pos=np.zeros((3,3)),nrm=np.zeros((3,3)),color=np.ones((3,4)),idx=np.array([[0,1,2]]),translucent=False)
g.points=SimpleNamespace(pos=np.zeros((4,3)),corner=np.zeros((4,2)),color=np.ones((4,4)),idx=np.array([[0,1,2],[0,2,3]]))
g.lines=SimpleNamespace(pos=np.zeros((4,3)),other=np.zeros((4,3)),corner=np.zeros((4,2)),color=np.ones((4,4)),idx=np.array([[0,1,2],[0,2,3]]))
with patch.object(vd,'gpu',MagicMock()),patch.object(dv,'gpu',MagicMock()),patch.object(vd,'depth_bias',return_value=0.),patch.object(vd,'view_info',return_value=(0,0,1,0)),patch.object(dv,'view_info',return_value=(0,0,1,0)),patch.object(vd,'get_shader',return_value=Shader()),patch.object(dv,'get_shader',return_value=Shader()),patch.object(vd,'_batch',return_value=Batch()),patch.object(dv,'_batch',return_value=Batch()):
    for xray in (False,True):
        dv.draw_preview(ctx,(g,dv.config(xray=xray)))
        # Point cloud without faces, mesh with all three domains.
        faces=g.faces
        g.faces=None
        dv.draw_preview(ctx,(g,dv.config(xray=xray)))
        g.faces=faces
print('Viewer Draw+ callback contract passed (mock GPU)')
