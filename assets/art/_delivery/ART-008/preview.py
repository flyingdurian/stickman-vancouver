import sys,json,math
from pathlib import Path
import numpy as np,trimesh
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);O=Path(sys.argv[2]);E=O/'assets/art/_delivery/ART-008';pack=json.loads((O/'assets/art/vehicles/damage/ART-008/sedan_wreckage_map.json').read_text());old=json.loads((D/'assets/art/vehicles/damage/ART-007/sedan_damage_map.json').read_text());src=trimesh.load(D/pack['source']['path'],force='scene',process=False)
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
W,H=420,285
light=np.array([-.4,.9,.5]);light/=np.linalg.norm(light)
def entries(s,exclude=()):
 for n in s.graph.nodes_geometry:
  if n in exclude:continue
  T,g=s.graph.get(n);m=s.geometry[g];v=trimesh.transform_points(m.vertices,T);c=np.array(m.visual.material.baseColorFactor[:3],float)/255;yield n,v,m.faces,np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def load(rec,root,exclude=()):return list(entries(trimesh.load(root/rec['path'],force='scene',process=False),exclude))
def scene(stage,region,detach=False):
 hide=old['base_adapter']['hide_source_nodes']+sum([r['hide_source_nodes'] for r in old['regions'].values()],[])+pack['regions']['roof']['hide_source_nodes']+sum([r['hide_source_nodes'] for r in pack['glass'].values()],[])+sum([r['hide_source_nodes'] for r in pack['wheels'].values()],[])
 for k,r in pack['regions'].items():
  if k!='roof' and stage>=3 and (region==k or region=='all'):hide+=r['hide_source_nodes']
 e=list(entries(src,hide))+load(old['base_adapter'],D)
 for k,r in old['regions'].items():
  j=stage if region==k or region=='all' else 0
  e+=load(pack['regions'][k]['stages'][str(j)],O) if j>=3 else load(r['stages'][str(j)],D,pack['regions'][k]['exclude_ART007_nodes'])
 j=stage if region in ('roof','all') and stage>=3 else 0;e+=load(pack['regions']['roof']['stages'][str(j)],O)
 for k,r in pack['glass'].items():
  j=0 if stage<=2 else (1 if stage==3 else 2) if region in ('all','roof') or (region.startswith('side') and k.endswith(region[-1])) or (region=='front' and k=='windshield') or (region=='rear' and k=='rear_window') else 0;e+=load(r['stages'][str(j)],O)
 for k,r in pack['wheels'].items():
  j=0 if stage<=2 else (1 if stage==3 else 2) if region=='all' or (region.startswith('side') and k.endswith(region[-1])) or (region in ('front','rear') and region in k) else 0;e+=load(r['stages'][str(j)],O)
 if detach:
  # illustrative removed parts on ground, not physical simulation
  keys=['front_hood','front_bumper','door_front_L','wheel_front_L'] if region=='all' else ['front_hood'] if region=='front' else ['rear_trunk_lid'] if region=='rear' else ['door_front_'+region[-1]]
  names=set(sum([pack['detachment_groups'][k] for k in keys],[]));e=[(n,v,f,c) for n,v,f,c in e if n not in names]
 return e

def render(stage,region,detach=False):
 e=scene(stage,region,detach);cam=np.array({'front':[3.7,3.4,4.8],'rear':[3.7,3.4,-4.8],'side_L':[5.5,3.2,2.1],'roof':[3.6,5,4.4],'all':[3.7,3.4,4.8]}[region]);target=np.array([0,.72,0]);fw=target-cam;fw/=np.linalg.norm(fw);rt=np.cross(fw,[0,1,0]);rt/=np.linalg.norm(rt);up=np.cross(rt,fw);foc=(H-18)*.82/math.tan(math.radians(29))
 def project(v):q=v-cam;z=q@fw;return np.stack([W/2+foc*(q@rt)/z,H/2-foc*(q@up)/z],-1),z
 im=Image.new('RGB',(W,H),(232,237,234));d=ImageDraw.Draw(im);faces=[]
 for _,v,f,c in e:
  tv=v[f];n=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);pp,z=project(tv);shade=np.clip(.58+.42*n@light,.4,1);colors=np.clip(shade[:,None]*c*255,0,255).astype(int)
  for i in np.flatnonzero(z.min(1)>.1):faces.append((z[i].mean(),pp[i],tuple(colors[i])))
 for _,v,c in sorted(faces,key=lambda x:x[0],reverse=True):d.polygon([tuple(p) for p in v],fill=c)
 d.rectangle((0,H-26,W,H),fill=(219,226,222));d.text((9,H-23),f'{region.upper()} | S{stage}'+(' / removed parts' if detach else ''),font=font(14,True),fill=(37,52,48));return im
rows=['front','rear','side_L','roof','all'];stages=[0,2,3,4,5];sheet=Image.new('RGB',(W*5,76+H*5),(217,225,220));dr=ImageDraw.Draw(sheet);dr.text((15,9),'ART-008 | Progressive local wreckage',font=font(28,True),fill=(32,47,42));dr.text((15,43),'Imported meshes • fixed camera by row • S2 baseline / S3–S5 new • final combined row removes selected components',font=font(16),fill=(42,59,51))
for i,r in enumerate(rows):
 for j,s in enumerate(stages):sheet.paste(render(s,r,r=='all' and s==5),(j*W,76+i*H))
sheet.save(E/'wreckage_contact.jpg',quality=86,optimize=True)
