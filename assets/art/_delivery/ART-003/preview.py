#!/usr/bin/env python3
"""Contact sheet from imported GLB geometry, not concept art. python preview.py REPO_ROOT"""
import sys,json
from pathlib import Path
import numpy as np,trimesh,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
root=Path(sys.argv[1]);art=root/'assets/art';out=art/'_delivery/ART-003';paths=[art/'world/interaction_props'/f'{n}.glb' for n in ['traffic_cone','anchored_bollard','movable_bin','lightweight_barrier','freestanding_bench']]+[art/'world/festival_kit'/f'{n}.glb' for n in ['festival_banner','portable_stall','festival_barricade']]
fig=plt.figure(figsize=(14,8),facecolor='#f0eee8');fig.suptitle('ART-003  /  STREET INTERACTION & FESTIVAL KIT',fontsize=19,fontweight='bold',color='#27353a',y=.96);fig.text(.5,.912,'Actual GLB reimports  •  individual framing, not shared scale  •  metres / +Y up / +Z forward',ha='center',fontsize=10,color='#546369')
for i,p in enumerate(paths):
 ax=fig.add_subplot(2,4,i+1,projection='3d');ax.set_facecolor('#f0eee8');s=trimesh.load(p,force='scene',process=False);d=json.loads(p.with_suffix('.delivery.json').read_text());b=s.bounds;ctr=b.mean(0);span=max(b[1]-b[0])*1.13;faces=[];colors=[]
 for n in s.graph.nodes_geometry:
  t,g=s.graph[n];m=s.geometry[g].copy();m.apply_transform(t);rgb=np.array(m.visual.material.baseColorFactor[:3],float)/255;norm=m.face_normals;shade=.52+.48*np.clip(norm@np.array([.4,.8,.447]),0,1);faces.extend(m.triangles[:,:,[0,2,1]]);colors.extend(np.clip(shade[:,None]*rgb,0,1))
 ax.add_collection3d(Poly3DCollection(faces,facecolors=colors,edgecolors='none'));ax.set_xlim(ctr[0]-span/2,ctr[0]+span/2);ax.set_ylim(ctr[2]-span/2,ctr[2]+span/2);ax.set_zlim(ctr[1]-span/2,ctr[1]+span/2);ax.set_box_aspect((1,1,1));ax.view_init(elev=20,azim=47);ax.set_axis_off();ax.set_title(p.stem.replace('_',' ').title(),fontsize=11,fontweight='bold',color='#27353a',pad=0);ax.text2D(.5,.02,f"{d['motion_class_suggestion'].upper()}  /  {d['triangles']} tris",transform=ax.transAxes,ha='center',fontsize=9,color='#546369')
fig.subplots_adjust(left=.025,right=.975,bottom=.04,top=.88,wspace=.03,hspace=.10);fig.savefig(out/'prop_contact.jpg',dpi=125,facecolor=fig.get_facecolor(),pil_kwargs={'quality':87});plt.close(fig)
