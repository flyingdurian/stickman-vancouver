from pathlib import Path
import json, math, sys
import numpy as np
import trimesh as tm
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'delivery'; A=ROOT/'assets/art'; D=A/'_delivery/ART-002'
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

# Actual GLB reimports, no engine rendering.
vehicles=['sedan','hatchback','police_cruiser'];im=Image.new('RGB',(1350,760),(216,226,224));d=ImageDraw.Draw(im);text(d,(22,18),'ART-002 / Vehicle fleet',28,True);text(d,(22,55),'Actual GLB reimport • front and rear three-quarter • closed doors',16)
for i,n in enumerate(vehicles):
 p=A/'vehicles'/f'{n}.glb';meta=json.loads(p.with_suffix('.delivery.json').read_text());items=load(p);card(im,15+i*445,90,430,325,items,n.replace('_',' ').title(),f"{meta['triangles']:,} triangles • +Z front",(4,2.2,6));card(im,15+i*445,425,430,320,items,'Rear three-quarter','Roofline and rear glazing',(-4,2,-6))
im.save(D/'vehicle_contact.jpg',quality=86,optimize=True)
names=['gastown_storefront_v2','curb_v2','waterfront_bench','waterfront_railing','street_sign_v2','cordova_sign','granville_sign','mountain_silhouette'];im=Image.new('RGB',(1280,720),(216,226,224));d=ImageDraw.Draw(im);text(d,(22,18),'ART-002 / Street and waterfront modules',28,True)
for i,n in enumerate(names):
 p=A/'world'/f'{n}.glb';card(im,12+(i%4)*318,65+(i//4)*323,306,310,load(p),n.replace('_',' ').title().replace('V2',''), 'Independent module',(2,1.1,6) if n!='mountain_silhouette' else (0,.2,1))
im.save(D/'world_contact.jpg',quality=82,optimize=True)
B=Path(sys.argv[2]);rig=json.loads((B/'stickman_base.rig.json').read_text());bone={x['name']:np.array(x['rest_world_translation_m']) for x in rig['joint_transforms']};v=json.loads((B/'variants.json').read_text());att=json.loads((A/'characters/accessories/variant_accessories.json').read_text());im=Image.new('RGB',(1200,790),(216,226,224));d=ImageDraw.Draw(im);text(d,(20,18),'ART-002 / Six shared-rig civilian identities',27,True)
for i,x in enumerate(att['attachments']):
 var=next(q for q in v['variants'] if q['id']==x['variant_id']);items=load(B/'stickman_base.glb',var['material_overrides_srgb_hex']);p=ROOT/x['path'];extra=load(p,{'accent':var['material_overrides_srgb_hex']['accent']});
 for m,c in extra:m.apply_translation(bone[x['attach_joint']]);items.append((m,c))
 for m,c in items:m.apply_scale(var['uniform_scale'])
 card(im,12+(i%3)*396,65+(i//3)*357,384,345,items,var['id'].replace('_',' ').title(),x['accessory_id'].replace('_',' '),(3,.8,5))
im.save(D/'accessory_contact.jpg',quality=83,optimize=True)
