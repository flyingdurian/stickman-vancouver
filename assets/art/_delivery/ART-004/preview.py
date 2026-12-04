from pathlib import Path
import argparse,io,zipfile,json
import numpy as np
import trimesh as tm
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--art001',type=Path,required=True);p.add_argument('--art002',type=Path,required=True);a=p.parse_args();root=a.output;D=root/'assets/art/_delivery/ART-004';W=root/'assets/art/world/destruction';F=root/'assets/art/characters/expressions';G=root/'assets/art/characters/equipment'
def load(p):return tm.load_scene(p,process=False)
def raw(b):return tm.load_scene(io.BytesIO(b),file_type='glb',process=False)
def meshes(scene,shift=(0,0,0),skip=(),explode=False):
 out=[]
 for n in scene.graph.nodes_geometry:
  if n in skip:continue
  T,g=scene.graph.get(n);m=scene.geometry[g];v=tm.transform_points(m.vertices,T)+shift
  if explode and n.startswith('fragment_'):
   c=T[:3,3];v+=np.array([c[0]*.30,(c[1]-scene.bounds.mean(0)[1])*.30,0.20+0.05*int(n[-2:])])
  rgba=np.asarray(m.visual.material.baseColorFactor,dtype=float);rgba=rgba/255 if rgba.max()>1 else rgba
  out.append((v,m.faces,rgba[:3]))
 return out
def render(ax,items,title,view=(.33,.18,1),bounds=None):
 cam=np.asarray(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);M=np.stack([right,up,cam],axis=1);tri=[];cols=[];depth=[]
 for v,f,c in items:
  vv=v@M;pts=vv[f];norm=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9);visible=(norm@cam)>1e-7
  if not visible.any():continue
  pts=pts[visible];norm=norm[visible];light=np.array([.28,.66,.69]);light/=np.linalg.norm(light);sh=.65+.35*np.maximum(0,norm@light);tri.extend(pts[:,:,:2]);depth.extend(pts[:,:,2].mean(1));lin=np.clip(c[None,:]*sh[:,None],0,1);cols.extend(np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055))
 if not tri:return
 order=np.argsort(depth);tri=np.asarray(tri)[order];cols=np.asarray(cols)[order];ax.add_collection(PolyCollection(tri,facecolors=cols,edgecolors=cols,linewidth=.25,antialiased=True));ax.autoscale_view();ax.set_aspect('equal');ax.set_axis_off();ax.set_title(title,fontsize=11,fontweight='bold',color='#20323B',pad=5)
 if bounds:ax.set_xlim(*bounds[0]);ax.set_ylim(*bounds[1])
with zipfile.ZipFile(a.art001) as z:
 base=raw(z.read('assets/art/characters/stickman_base.glb'));rig=json.loads(z.read('assets/art/characters/stickman_base.rig.json'));joint={j['name']:np.array(j['rest_world_translation_m']) for j in rig['joint_transforms']}
fig,ax=plt.subplots(4,4,figsize=(14,11),facecolor='#F1F3F1');fig.subplots_adjust(top=.925,bottom=.035,left=.035,right=.965,wspace=.13,hspace=.35);fig.suptitle('ART-004  /  Physics Toybox — imported asset geometry',fontsize=21,fontweight='bold',color='#20323B');
for a1,(n,ex,t) in zip(ax[0],[('toy_wall_intact',False,'Wall · intact'),('toy_wall_fragments',True,'Wall · 8 toy chunks'),('toy_window_intact',False,'Window · intact'),('toy_window_fragments',True,'Window · 4 toy chunks')]):render(a1,meshes(load(W/(n+'.glb')),explode=ex),t,view=(.42,.2,1))
# Crop actual base face geometry to head; keep only triangles whose vertices are above neck.
head=[]
for v,f,c in meshes(base):
 keep=(v[f][:,:,1] > 1.30).all(1)
 if keep.any():head.append((v-joint['head'],f[keep],c))
for i,n in enumerate(['neutral','happy','angry','surprised','worried','dazed']):render(ax.flat[4+i],head+meshes(load(F/(n+'.glb'))),n.title(),view=(0,0,1),bounds=([-.27,.27],[-.27,.29]))
for i,n in enumerate(['ridge_helmet','harbour_guard','pulse_cuff_L']):
 meta=json.loads((G/(n+'.delivery.json')).read_text());s=load(G/(n+'.glb'));render(ax.flat[10+i],meshes(base)+meshes(s,joint[meta['attachment']['joint']]),n.replace('_',' ').title(),view=(.22,.07,1),bounds=([-.65,.65],[-.04,1.85]))
with zipfile.ZipFile(a.art002) as z:
 for i,n in enumerate(['sedan','hatchback','police_cruiser']):
  s=raw(z.read('assets/art/vehicles/'+n+'.glb'));T,g=s.graph.get('front_bumper');bumper=load(root/'assets/art/vehicles/damage/front_bumper_fixture.glb');meta=json.loads((root/'assets/art/vehicles/damage/front_bumper_fixture.delivery.json').read_text())['fleet'][n];off=np.array(meta['translation_m'])+[0,-.05,.36];parts=[]
  for v,f,c in meshes(bumper):parts.append((v*np.array(meta['scale'])+off,f,c))
  render(ax.flat[13+i],meshes(s,skip=['front_bumper'])+parts,n.replace('_',' ').title()+' · detached',view=(.8,.44,1))
fig.savefig(D/'contact.jpg',dpi=120,pil_kwargs={'quality':88,'optimize':True});plt.close(fig)
