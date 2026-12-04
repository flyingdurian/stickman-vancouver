from pathlib import Path
import json, math, sys
import numpy as np
import trimesh as tm
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'delivery'; A=ROOT/'assets/art'; D=A/'_delivery/ART-001'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(s,b=False):return ImageFont.truetype(BOLD if b else FONT,s)
def color(m):
 a=np.asarray(m.visual.material.baseColorFactor[:3],float)/255;return np.round(255*np.where(a<=.0031308,12.92*a,1.055*a**(1/2.4)-.055)).astype(int)
def hexrgb(h):return np.array([int(h[i:i+2],16) for i in (1,3,5)])
def load(p,over=None):
 s=tm.load(p,force='scene',process=False);items=[]
 for n in s.graph.nodes_geometry:
  tr,key=s.graph.get(n);m=s.geometry[key].copy();m.apply_transform(tr);k=m.visual.material.name;c=hexrgb(over[k]) if over and k in over else color(m);items.append((m,c))
 return items

def render(items,size,view=(3,1.8,5),pad=.12,extent=None):
 w,h=size;bg=(230,235,233);im=Image.new('RGB',(w,h),bg);draw=ImageDraw.Draw(im);cam=np.array(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);basis=np.stack([right,up,cam],axis=1)
 projected=[np.asarray(m.vertices)@basis for m,c in items];bounds=np.concatenate(projected);mn=bounds[:,:2].min(0);mx=bounds[:,:2].max(0);center=(mn+mx)/2;extent2=mx-mn;scale=min(w*(1-2*pad)/extent2[0],h*(1-2*pad)/extent2[1]) if extent is None else extent;light=np.array([-.5,1,.8]);light/=np.linalg.norm(light);tris=[]
 for (m,c),v in zip(items,projected):
  pp=(v[:,:2]-center)*scale;pp[:,0]+=w/2;pp[:,1]=h/2-pp[:,1];norms=m.face_normals;shade=.62+.38*np.maximum(0,norms@light)
  for i,face in enumerate(m.faces):
   coords=pp[face];depth=v[face,2].mean();rgb=tuple(np.clip(c*shade[i],0,255).astype(int));tris.append((v[face,2],coords,rgb))
 pixels=np.full((h,w,3),bg,dtype=np.uint8); zbuf=np.full((h,w),-np.inf,dtype=np.float32)
 for zs,pts,c in tris:
  x0=max(0,int(np.floor(pts[:,0].min())));x1=min(w-1,int(np.ceil(pts[:,0].max())));y0=max(0,int(np.floor(pts[:,1].min())));y1=min(h-1,int(np.ceil(pts[:,1].max())))
  if x1<x0 or y1<y0:continue
  a,b,cc=pts;den=(b[1]-cc[1])*(a[0]-cc[0])+(cc[0]-b[0])*(a[1]-cc[1])
  if abs(den)<1e-10:continue
  yy,xx=np.ogrid[y0:y1+1,x0:x1+1];u=((b[1]-cc[1])*(xx+.5-cc[0])+(cc[0]-b[0])*(yy+.5-cc[1]))/den;v=((cc[1]-a[1])*(xx+.5-cc[0])+(a[0]-cc[0])*(yy+.5-cc[1]))/den;q=1-u-v;z=u*zs[0]+v*zs[1]+q*zs[2];sub=zbuf[y0:y1+1,x0:x1+1];mask=(u>=-1e-6)&(v>=-1e-6)&(q>=-1e-6)&(z>sub);sub[mask]=z[mask];pixels[y0:y1+1,x0:x1+1][mask]=c
 return Image.fromarray(pixels)

def text(d,xy,t,s=18,b=False,col=(37,54,60)):d.text(xy,t,font=f(s,b),fill=col)
def card(im,x,y,w,h,items,label,sub,view):
 d=ImageDraw.Draw(im);d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill=(246,248,245),outline=(189,202,201),width=1);im.paste(render(items,(w-20,h-80),view), (x+10,y+10));text(d,(x+15,y+h-60),label,20,True);text(d,(x+15,y+h-32),sub,14)
base=A/'characters/stickman_base.glb';v=json.loads((A/'characters/variants.json').read_text());rig=json.loads((A/'characters/stickman_base.rig.json').read_text());bones={x['name']:np.array(x['rest_world_translation_m']) for x in rig['joint_transforms']}
# Base actual imported mesh in two directions; each variant is imported geometry recoloured + its specified JSON primitives.
im=Image.new('RGB',(1600,1020),(216,226,224));d=ImageDraw.Draw(im);text(d,(30,24),'STICKMAN: VANCOUVER   /   ART-001A–B',30,True);text(d,(30,66),'Shared skin • nominal 1.75 m • actual GLB mesh reimport + descriptive variant previews',18)
items=load(base);card(im,25,112,375,420,items,'Base / front','A-pose • 18 named joints',(0,.07,1));card(im,415,112,375,420,items,'Base / three-quarter','Rigid skin • 4,544 triangles',(3,.7,5))
for i,var in enumerate(v['variants']):
 items=load(base,var['material_overrides_srgb_hex']);over=var['material_overrides_srgb_hex'];scale=var['uniform_scale']
 for aid in var['accessory_ids']:
  a=v['accessory_catalog'][aid];joint=bones[a['attach_joint']]
  for p in a['primitives']:
   if p['shape']=='ellipsoid':m=tm.creation.icosphere(subdivisions=2,radius=1);m.apply_scale(p['radii_m'])
   else:m=tm.creation.box(extents=p['size_m'])
   m.apply_translation(joint+np.array(p['center_m']));items.append((m,hexrgb(over.get(p['material_slot'],'#738E91'))))
 for m,c in items:m.apply_scale(scale)
 pos=[(805,112),(1195,112),(25,552),(415,552),(805,552),(1195,552)][i];card(im,*pos,375,420,items,var['id'].replace('_',' ').title(),f"{scale:.2f}× • {', '.join(var['accessory_ids']) or 'no accessory'}",(3,.7,5))
text(d,(30,988),'Variant accessories shown from JSON primitives; not independently imported meshes. Not an engine screenshot.',14)
im.save(D/'characters_contact.png')
im=Image.new('RGB',(1600,1130),(216,226,224));d=ImageDraw.Draw(im);text(d,(30,24),'STICKMAN: VANCOUVER   /   ART-001C–F',30,True);text(d,(30,66),'Landmark silhouette kit • independent glTF reimports • fictionalized dimensions',18)
card(im,25,110,760,465,load(A/'world/canada_place.glb'),'Canada Place','Five distinct tensioned sails • 1,860 triangles',(4,3,3))
card(im,800,110,775,465,load(A/'world/harbour_centre.glb'),'Harbour Centre','Office tower + observation saucer • 1,944 triangles',(4,1.2,5))
card(im,25,590,550,495,load(A/'world/steam_clock.glb'),'Gastown Steam Clock','Four dial faces • 3,216 triangles',(3,1,5))
card(im,590,590,985,495,load(A/'world/street_kit.glb'),'Street kit','Six independent module roots • 3,996 triangles',(0,1,7))
text(d,(30,1100),'Preview staging only; not city placement, runtime lighting, collision simulation or creative acceptance.',14)
im.save(D/'world_contact.png')
