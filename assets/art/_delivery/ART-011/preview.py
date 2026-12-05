"""Actual imported geometry preview, same camera; separated pieces illustrative, not gameplay physics."""
import sys,json,math
from pathlib import Path
import numpy as np,trimesh as tm
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art';E=A/'_delivery/ART-011';env=json.loads((A/'world/destruction/ART-011/environment_map.json').read_text());vm=json.loads((A/'vehicles/damage/ART-011/vehicle_visual_map.json').read_text());old=json.loads((D/'assets/art/vehicles/damage/ART-008/sedan_wreckage_map.json').read_text());prior=json.loads((D/'assets/art/vehicles/damage/ART-007/sedan_damage_map.json').read_text());
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def load(p,hide=()):
 s=tm.load(p,force='scene',process=False);out=[]
 for node in sorted(s.graph.nodes_geometry):
  if node in hide:continue
  T,n=s.graph.get(node);m=s.geometry[n].copy();m.apply_transform(T);c=np.array(m.visual.material.baseColorFactor[:3],float)/255;c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055);out.append((node,m,c))
 return out
def render(items,size,view,scale,center):
 W,H=size;cam=np.array(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);light=np.array([-.3,.9,.5]);light/=np.linalg.norm(light);im=Image.new('RGB',(W,H),(232,237,234));dr=ImageDraw.Draw(im);faces=[];cen=np.array([np.dot(center,right),np.dot(center,up)])
 for n,m,c in items:
  tv=m.vertices[m.faces];nr=m.face_normals;shade=np.clip(.54+.46*(nr@light),.34,1);cols=np.clip(shade[:,None]*c*255,0,255).astype(int);dep=tv.mean(1)@cam;pr=np.stack([W/2+scale*(tv@right-cen[0]),H/2-scale*(tv@up-cen[1])],axis=-1)
  for i in np.where(nr@cam>-.03)[0]:faces.append((tv[i]@cam,pr[i],tuple(cols[i])))
 pixels=np.full((H,W,3),(232,237,234),dtype=np.uint8);zbuf=np.full((H,W),-np.inf,dtype=np.float32)
 for zs,pts,c in faces:
  x0=max(0,int(np.floor(pts[:,0].min())));x1=min(W-1,int(np.ceil(pts[:,0].max())));y0=max(0,int(np.floor(pts[:,1].min())));y1=min(H-1,int(np.ceil(pts[:,1].max())))
  if x1<x0 or y1<y0:continue
  a,b,cc=pts;den=(b[1]-cc[1])*(a[0]-cc[0])+(cc[0]-b[0])*(a[1]-cc[1])
  if abs(den)<1e-10:continue
  yy,xx=np.ogrid[y0:y1+1,x0:x1+1];u=((b[1]-cc[1])*(xx+.5-cc[0])+(cc[0]-b[0])*(yy+.5-cc[1]))/den;v=((cc[1]-a[1])*(xx+.5-cc[0])+(a[0]-cc[0])*(yy+.5-cc[1]))/den;q=1-u-v;z=u*zs[0]+v*zs[1]+q*zs[2];sub=zbuf[y0:y1+1,x0:x1+1];mask=(u>=-1e-6)&(v>=-1e-6)&(q>=-1e-6)&(z>sub);sub[mask]=z[mask];pixels[y0:y1+1,x0:x1+1][mask]=c
 return Image.fromarray(pixels)
W,H=360,280;im=Image.new('RGB',(3*W,70+2*H),(215,225,222));dr=ImageDraw.Draw(im);dr.text((12,10),'ART-011 | Local environment fracture kit',font=font(26,True),fill=(34,49,49));dr.text((12,42),'Actual reimported convex chunks • fixed view and scale • separated pose is an illustration',font=font(14),fill=(45,61,61))
for ri,(k,scale,center,view) in enumerate([('wall_panel',100,[0,.975,0],(2,1,5)),('floor_tile',125,[0,-.06,0],(2,4,4))]):
 m=env['modules'][k]
 for ci,label in enumerate(['intact','damaged','fractured']):
  row=m['states'][label];items=load(O/row['path']);
  if label=='fractured':
   # separate a few eligible fragments, illustrative transforms only
   allowed={x['node'] for x in row['nodes'] if x['eligible_detach']}; chosen=sorted(allowed)[::2]
   for i,(n,mesh,c) in enumerate(items):
    owner=next((j for j,c0 in enumerate(chosen) if n==c0 or n.startswith(c0+'_facing_')),None)
    if owner is not None:mesh.apply_translation([.16*np.sin(owner*2.1),(.17+.07*(owner%2)) if k=='floor_tile' else -.14+.08*(owner%3),.24+.10*(owner%3)])
  im.paste(render(items,(W-6,H-31),view,scale,center),(ci*W+3,70+ri*H+3));dr.text((ci*W+9,70+ri*H+H-23),f'{k.replace("_"," ").title()} / {label.title()}',font=font(15,True),fill=(38,54,54))
im.save(E/'environment_contact.jpg',quality=88,optimize=True)
# Actual missing-wheel support and deeper S5 exposed replacement previews: close view of each attachment with source context.
W,H=340,255;im=Image.new('RGB',(3*W,70+2*H),(215,225,222));dr=ImageDraw.Draw(im);dr.text((12,10),'ART-011 | Wreckage detail and lost-wheel support',font=font(25,True),fill=(34,49,49));dr.text((12,42),'Actual GLB reimports • decorative support follows confirmed detach • no new traction or collider',font=font(14),fill=(45,61,61))
for i,rec in enumerate(vm['assets']):
 x=i%3*W;y=70+i//3*H;items=load(O/rec['path']);p=rec.get('source_pivot_matrix_row_major');center=np.array(p)[:3,3] if p else np.array(rec['bounds_m']).mean(0);view=(3,.8,2) if 'component_id' in rec and rec['component_id'].endswith('L') else (-3,.8,2) if 'component_id' in rec else (3,2,4 if rec['region_id']=='front' else -4);scale=420 if p else 160
 if p:
  # show exact original wheel in a separate comparison panel, not duplicate geometry in attachment preview
  source=load(D/'assets/art/vehicles/sedan.glb');pref=rec['source_wheel_pivot']+'_';source=[a for a in source if a[0].startswith(pref)];a=render(source,(155,H-36),view,205,center);b=render(items,(170,H-36),view,205,center);im.paste(a,(x+3,y+3));im.paste(b,(x+162,y+3));label=rec['component_id']+' | original / missing'
 else:
  oldrow=old['regions'][rec['region_id']]['stages']['5'];before=[a for a in load(D/oldrow['path']) if a[0] in rec['replace_ART008_nodes']];im.paste(render(before,(155,H-36),view,96,center),(x+3,y+3));im.paste(render(items,(170,H-36),view,96,center),(x+162,y+3));label=rec['region_id']+' S5 | previous / folded'
 dr.text((x+7,y+H-23),label,font=font(14,True),fill=(38,54,54))
im.save(E/'vehicle_contact.jpg',quality=87,optimize=True)
