"""Offline perspective preview, assembled from actual imported sedan and stage GLBs.
Usage: python preview_vehicle.py ART002_REPO OUTPUT_REPO. 58 degree vertical FOV, ~6m camera offset approximates RY02, not runtime screenshots."""
import sys,json,math,copy
from pathlib import Path
import numpy as np,trimesh
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art';E=A/'_delivery/ART-007';pack=json.loads((A/'vehicles/damage/ART-007/sedan_damage_map.json').read_text());src=trimesh.load(D/pack['source']['path'],force='scene',process=False)
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
W,H=490,330; light=np.array([-.4,.9,.5]);light/=np.linalg.norm(light)
def entries(sc,exclude=()):
 for n in sc.graph.nodes_geometry:
  if n in exclude:continue
  T,g=sc.graph.get(n);m=sc.geometry[g];v=trimesh.transform_points(m.vertices,T);col=np.array(m.visual.material.baseColorFactor[:3],float)/255;col=np.where(col<=.0031308,col*12.92,1.055*col**(1/2.4)-.055);yield n,v,m.faces,col

def render(region,stage,detach=False):
 v=pack['regions'][region];rec=v['stages'][str(stage)];hide=pack['base_adapter']['hide_source_nodes']+sum([a['hide_source_nodes'] for a in pack['regions'].values()],[]);e=list(entries(src,hide))+list(entries(trimesh.load(O/pack['base_adapter']['path'],force='scene',process=False)));
 for r,rr in pack['regions'].items():e+=list(entries(trimesh.load(O/rr['stages'][str(stage if r==region else 0)]['path'],force='scene',process=False)))
 if detach:
  detached={'front':['front_hood','front_bumper','headlamp_L'],'rear':['rear_trunk_lid','rear_bumper','taillamp_R'],'side_L':['mirror_L'],'side_R':['mirror_R']}[region];p=[]
  for n,vs,f,col in e:
   if n in detached:
    cent=vs.mean(0);off=np.array([1.3 if region!='side_R' else -1.5,.25, .8 if region=='front' else -.8]); rot=trimesh.transformations.rotation_matrix(.5,[0,1,1]); vs=trimesh.transform_points(vs-cent,rot)+cent+off;vs[:,1]-=vs[:,1].min()-.05
   p.append((n,vs,f,col))
  e=p
 cam=np.array({'front':[3.6,3.35,4.8],'rear':[3.6,3.35,-4.8],'side_L':[5.5,3.15,2.1],'side_R':[-5.5,3.15,-2.1]}[region]);target=np.array([0,.72,0]);forward=target-cam;forward/=np.linalg.norm(forward);right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,forward);focal=(H-24)/2/math.tan(math.radians(58/2))
 def project(v):q=v-cam; z=q@forward;return np.stack([W/2+focal*(q@right)/z,H/2+8-focal*(q@up)/z],-1),z
 im=Image.new('RGB',(W,H),(227,231,228));d=ImageDraw.Draw(im);d.rounded_rectangle((1,1,W-2,H-2),radius=9,fill=(239,241,237),outline=(198,208,201));
 for a in range(-4,5):
  for v in [np.array([[a,0,-4],[a,0,4]]),np.array([[-4,0,a],[4,0,a]])]:
   pp,z=project(v)
   if z.min()>.1:d.line([tuple(p) for p in pp],fill=(216,223,218),width=1)
 faces=[]
 for _,verts,f,col in e:
  tv=verts[f];norm=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12);cen=tv.mean(1);vis=np.sum(norm*(cam-cen),axis=1)>0; pp,z=project(tv);shade=np.clip(.56+.44*norm@light,.40,1.0);colors=np.clip(shade[:,None]*col*255,0,255).astype(int)
  for i in np.flatnonzero(vis&(z.min(1)>.1)):faces.append((z[i].mean(),pp[i],tuple(colors[i])))
 for _,v,c in sorted(faces,key=lambda x:x[0],reverse=True):d.polygon([tuple(p) for p in v],fill=c)
 d.rectangle((7,H-27,W-7,H-5),fill=(239,241,237));d.text((13,H-25),'Detached part placement illustration' if detach else ['S0 • Intact','S1 • Moderate','S2 • Severe'][stage],font=font(14,True),fill=(47,63,54));return im
head=91; sheet=Image.new('RGB',(4*W+36,head+4*(H+6)+12),(224,230,225));d=ImageDraw.Draw(sheet);d.text((20,12),'ART-007 | MODULAR SEDAN DAMAGE',font=font(30,True),fill=(31,45,38));d.text((20,54),'Actual imported meshes • matched 58° FOV and representative Rainline camera distance • detachment poses illustrative, not live physics',font=font(17),fill=(47,65,56))
for i,r in enumerate(['front','rear','side_L','side_R']):
 for j in range(4):
  img=render(r,min(j,2),j==3); x=18+j*W;y=head+i*(H+6);sheet.paste(img,(x,y));d.text((x+12,y+8),r.upper().replace('_',' '),font=font(15,True),fill=(54,73,63))
sheet.save(E/'vehicle_damage_contact.jpg',quality=90,optimize=True)
