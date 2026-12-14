"""Switch selected teaching graphs to the shared real point cloud.

Run only after prepare_bridge_data.py has created and verified the data.
"""
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
folder=root/'json_examples'/'Sverchok-Open3d'/'Point Cloud'
examples={
    'uniform_and_voxel_downsample': {'Point Cloud Downsample.001': {'voxel_size': .06}},
    'statistical_outlier_removal': {'Point Cloud Outlier Removal': {'nb_neighbors':20,'std_ratio':1.5},
                                    'Point Cloud Draw Viewer.001':{'use_colors':False,'point_color':[1.,.15,.05,1.]}},
    'ransac_plane_segmentation': {'Point Cloud Segment Plane':{'threshold':.035,'iterations':400},
                                  'Point Cloud Draw Viewer.001':{'use_colors':False,'point_color':[1.,.3,.1,1.]}},
    'farthest_point_sampling': {'Point Cloud Farthest Sampling':{'count':1500},
                                'Point Cloud Draw Viewer':{'point_size':3}},
    'convex_hull': {'Triangle Mesh Draw Viewer':{'show_faces':False,'show_edges':True},
                    'Point Cloud Draw Viewer':{'activate':True,'point_size':2}},
    'estimate_and_orient_normals': {'Point Cloud Orient Normals':{'mode':'CONSISTENT','k':20},
                                    'Point Cloud Draw Viewer':{'normal_length':.08,'max_normals':4000,'point_size':2}},
}
assert (root/'example_data'/'pittsburgh_bridge.ply').is_file()
for name,updates in examples.items():
    path=folder/(name+'.json')
    d=json.loads(path.read_text())
    if 'Open3D Import' not in d['nodes']:
        nodes=d['nodes']
        original=nodes['Vector P Field'].copy()
        original.update(bl_idname='SvO3ImportNode',label='',params={'source':'PITTSBURGH_BRIDGE'})
        d['nodes']={k:v for k,v in nodes.items() if k not in ('Vector P Field','Point Cloud In')}
        d['nodes']['Open3D Import']=original
        d['framed_nodes'].pop('Vector P Field')
        d['framed_nodes'].pop('Point Cloud In')
        d['framed_nodes']['Open3D Import']='Frame'
        d['update_lists']=[['Open3D Import' if a=='Point Cloud In' else a,ao,b,bi]
                           for a,ao,b,bi in d['update_lists'] if b!='Point Cloud In']
    d['nodes']['Frame']['label']='01 · Pittsburgh Bridge — bundled real RGB scan (CC0), centered and reduced'
    if name=='estimate_and_orient_normals':
        d['nodes']['Frame.001']['label']='02 · Estimate normals and orient them consistently across the scan'
    for node,params in updates.items():
        d['nodes'][node]['params'].update(params)
    path.write_text(json.dumps(d,indent=2)+'\n')
doc=root/'docs'/'open3d_examples.md'
s=doc.read_text().replace('No external scan files are needed.','No external scan files are needed. Six Point Cloud examples use the bundled [Pittsburgh Bridge scan](../example_data/LICENSE.md); the others retain synthetic inputs for controlled comparisons.').replace('Estimate point normals and orient them toward +Z.','Estimate and consistently orient normals on a real scan.').replace('Compare inliers and outliers of a noisy synthetic cloud.','Compare inliers and outliers of the real bridge scan.').replace('Fit a dominant plane to a noisy nearly planar cloud.','Fit a dominant plane to the real bridge scan.')
doc.write_text(s)
