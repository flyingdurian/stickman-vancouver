"""Render actual imported injury meshes on source geometry and sample the effect data.
Usage: python preview_damage.py <dependency root> <delivery root>.
"""
from pathlib import Path
import sys,json,numpy as np,math
import trimesh as tm
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from scipy.spatial.transform import Rotation
from matplotlib.colors import to_rgb
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art';E=A/'_delivery/ART-006';inj=json.loads((A/'characters/injury/ART-006_injury_map.json').read_text());fx=json.loads((A/'effects/ART-006/impact_presets.json').read_text());rig=json.loads((D/'assets/art/characters/stickman_base.rig.json').read_text());joints={j['name']:np.array(j['rest_world_translation_m']) for j in rig['joint_transforms']}
def meshes(scene,shift=(0,0,0),rotation=(0,0,0,1),scale=(1,1,1)):
 out=[]
 for n in scene.graph.nodes_geometry:
  T,g=scene.graph.get(n);m=scene.geometry[g];v=Rotation.from_quat(rotation).apply(tm.transform_points(m.vertices,T)*scale)+shift;rgba=np.asarray(m.visual.material.baseColorFactor,dtype=float);rgba=rgba/255 if rgba.max()>1 else rgba;out.append((v,m.faces,rgba[:3]))
 return out
def render(ax,items,title,view=(0,0,1),bounds=None):
 cam=np.array(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);M=np.stack([right,up,cam],axis=1);tri=[];cols=[];depth=[]
 for v,f,c in items:
  vv=v@M;pts=vv[f];norm=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9);visible=(norm@cam)>1e-7
  if not visible.any():continue
  pts=pts[visible];norm=norm[visible];light=np.array([.28,.66,.69]);light/=np.linalg.norm(light);sh=.65+.35*np.maximum(0,norm@light);tri.extend(pts[:,:,:2]);depth.extend(pts[:,:,2].mean(1));lin=np.clip(c[None,:]*sh[:,None],0,1);cols.extend(np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055))
 # Pixel z buffer: close surface layers cannot be drawn reliably by centroid sorting.
 if bounds is None:raise ValueError('explicit preview bounds required')
 W=480; H=max(140,int(W*(bounds[1][1]-bounds[1][0])/(bounds[0][1]-bounds[0][0])));rgb=np.full((H,W,3),[241,243,241],dtype=np.uint8);zbuf=np.full((H,W),-np.inf)
 for v,f,c in items:
  vv=v@M; tv=vv[f];normal=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-9);visible=(normal@cam)>1e-7;light=np.array([.28,.66,.69]);light/=np.linalg.norm(light);sh=.65+.35*np.maximum(0,normal@light);lin=np.clip(c[None,:]*sh[:,None],0,1);clr=(np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055)*255).astype(np.uint8)
  for i in np.where(visible)[0]:
   p=tv[i].copy();p[:,0]=(p[:,0]-bounds[0][0])/(bounds[0][1]-bounds[0][0])*(W-1);p[:,1]=(bounds[1][1]-p[:,1])/(bounds[1][1]-bounds[1][0])*(H-1);xlo=max(0,int(np.floor(p[:,0].min())));xhi=min(W-1,int(np.ceil(p[:,0].max())));ylo=max(0,int(np.floor(p[:,1].min())));yhi=min(H-1,int(np.ceil(p[:,1].max())))
   if xlo>xhi or ylo>yhi:continue
   X,Y=np.meshgrid(np.arange(xlo,xhi+1),np.arange(ylo,yhi+1));v1=p[1,:2]-p[0,:2];v2=p[2,:2]-p[0,:2];det=v1[0]*v2[1]-v1[1]*v2[0]
   if abs(det)<1e-9:continue
   dx=X-p[0,0];dy=Y-p[0,1];u=(dx*v2[1]-dy*v2[0])/det;w=(v1[0]*dy-v1[1]*dx)/det;z=p[0,2]+u*(p[1,2]-p[0,2])+w*(p[2,2]-p[0,2]);view=zbuf[ylo:yhi+1,xlo:xhi+1];m=(u>=-1e-8)&(w>=-1e-8)&(u+w<=1+1e-8)&(z>view);view[m]=z[m];rgb[ylo:yhi+1,xlo:xhi+1][m]=clr[i]
 ax.imshow(rgb,extent=[*bounds[0],*bounds[1]],interpolation='antialiased');ax.set_aspect('equal');ax.set_axis_off();ax.set_title(title,fontsize=10,fontweight='bold',color='#23323C',pad=5)

base=meshes(tm.load(D/'assets/art/characters/stickman_base.glb',force='scene'));head=[]
for v,f,c in base:
 keep=(v[f][:,:,1]>1.30).all(1)
 if keep.any():head.append((v-joints['head'],f[keep],c))
def mark(region):
 x=inj['regions'][region];return meshes(tm.load(O/x['asset'],force='scene'),joints[x['joint']]+x['translation_m'],x['rotation_xyzw'],x['scale'])
fig,ax=plt.subplots(3,4,figsize=(13.5,8.7),facecolor='#F1F3F1');fig.subplots_adjust(top=.88,bottom=.055,left=.04,right=.96,wspace=.18,hspace=.42);fig.suptitle('ART-006  /  Localized injuries & reusable impact accents',fontsize=20,fontweight='bold',color='#20323B',y=.976);fig.text(.5,.928,'Top row: actual source + imported mark geometry  |  Lower rows: sampled deterministic effect paths at 70 ms',ha='center',fontsize=10,color='#41525A')
render(ax[0,0],head+meshes(tm.load(A/'characters/injury/face_marks.glb',force='scene')),'Bare head · marks',bounds=([-.25,.25],[-.25,.25]));render(ax[0,1],head+meshes(tm.load(D/'assets/art/characters/expressions/angry.glb',force='scene'))+meshes(tm.load(A/'characters/injury/face_marks_expression.glb',force='scene')),'Angry · expression-fit marks',bounds=([-.25,.25],[-.25,.25]));render(ax[0,2],base+mark('torso')+mark('arm_L')+mark('arm_R'),'Torso and arm scuffs',bounds=([-.52,.52],[.70,1.34]));render(ax[0,3],base+mark('leg_L')+mark('leg_R'),'Left / right leg scuffs',bounds=([-.29,.29],[.18,.52]))
def val(c,t):return float(np.interp(t,np.array(c)[:,0],np.array(c)[:,1]))
def draw_layer(a,l,t):
 alpha=val(l['alpha'],t);col=l['rgba_srgb'];shape=l['shape'];a.set_aspect('equal');
 if shape=='ring':
  r=val(l['radius_m'],t);u=np.linspace(0,2*np.pi,l['segments']+1);a.plot(r*np.cos(u),r*np.sin(u),color=col,alpha=alpha,lw=2.5)
 elif shape=='spark_streaks':
  f=val(l['travel_fraction'],t)
  for q in l['instances']:
   v=np.array(q['from_m']);w=np.array(q['to_m']);p=v+(w-v)*f;d=w-v;d/=np.linalg.norm(d);tail=p-d*q['length_m'];a.plot([tail[0],p[0]],[tail[1],p[1]],color=col,lw=2.5,alpha=alpha,solid_capstyle='round')
 elif shape=='lightning_polylines':
  for q in l['paths_m']:
   p=np.array(q);a.plot(p[:,0],p[:,1],color=col,lw=3.1,alpha=alpha);a.plot(p[:,0],p[:,1],color='#F9F8FF',lw=.85,alpha=alpha)
 else:
  s=val(l['size_m'],t)
  for p in fx['glyph_normalized_xy_paths'][shape]:
   p=np.array(p)*s;a.plot(p[:,0],p[:,1],color=col,lw=3.2,alpha=alpha,solid_capstyle='round',solid_joinstyle='round')
for a,(k,v) in zip(ax.flat[4:],fx['presets'].items()):
 a.set_facecolor('#28343D');a.set_xlim(-.55,.55);a.set_ylim(-.55,.55);a.set_aspect('equal');a.set_xticks([]);a.set_yticks([]);[sp.set_visible(False) for sp in a.spines.values()];a.set_title(k.replace('_',' ').title()+(' · opt-in' if k=='bleed' else ''),fontsize=10,fontweight='bold',color='#23323C');
 for l in v['layers']:draw_layer(a,l,.07)
fig.savefig(E/'damage_effect_contact.jpg',dpi=110,pil_kwargs={'quality':88,'optimize':True});plt.close(fig)
