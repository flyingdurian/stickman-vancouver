"""Render a contact sheet from actual ART-001 skin vertices evaluated using ART-007 local keys.
Usage: python preview.py BASE_GLB DELIVERY_ROOT. Requires numpy, scipy, Pillow.
"""
import sys, pathlib, json, struct, math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from PIL import Image,ImageDraw,ImageFont
P=pathlib.Path; base=P(sys.argv[1]); root=P(sys.argv[2]); out=root/'assets/art/_delivery/ART-007'; pack=json.loads((root/'assets/art/characters/motion/ART-007_motion.json').read_text()); data=base.read_bytes(); n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n]);b=data[28+n:];r=pack['source_rig'];rest=np.array(r['rest_local_translation_m']);parents=r['parents'];restworld=rest.copy()
for i,p in enumerate(parents):
 if p>=0:restworld[i]+=restworld[p]
def read(k):
 a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];d={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=d,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
parts=[]
for pr in g['meshes'][0]['primitives']:
 a=pr['attributes'];ix=read(a['JOINTS_0'])[:,0].astype(int);v=read(a['POSITION'])-restworld[ix];tri=read(pr['indices']).reshape(-1,3);col=np.array(g['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]);col=np.where(col<=.0031308,col*12.92,1.055*col**(1/2.4)-.055);parts.append((v,ix,tri,col))
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';boldpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';font=lambda size,bold=False:ImageFont.truetype(boldpath if bold else fontpath,size)
W,H=270,226; scale=97; camera=np.array([.87,.27,1.45]);camera/=np.linalg.norm(camera);right=np.cross([0,1,0],camera);right/=np.linalg.norm(right);up=np.cross(camera,right);light=np.array([.4,.85,.45]);light/=np.linalg.norm(light)
def render(c,t,caption):
 f=c['frames']; times=np.array([a['t'] for a in f]);rot=np.array([a['q'] for a in f]);pv=np.array([a['p'] for a in f]);q=[Slerp(times,Rotation.from_quat(rot[:,i]))([t]).as_matrix()[0] for i in range(18)];p=np.array([np.interp(t,times,pv[:,i]) for i in range(3)]);xyz=np.zeros((18,3));M=np.zeros((18,3,3));
 for i,pa in enumerate(parents):
  tr=p if i==1 else rest[i];xyz[i]=tr if pa<0 else xyz[pa]+M[pa]@tr;M[i]=q[i] if pa<0 else M[pa]@q[i]
 def project(v):return np.stack([W/2+scale*(v@right),H-31-scale*(v@up)],axis=-1)
 im=Image.new('RGB',(W,H),(239,241,239));d=ImageDraw.Draw(im);d.rounded_rectangle((1,1,W-2,H-2),radius=9,fill=(245,246,242),outline=(214,220,215));
 for a in np.arange(-.8,1,.4):
  d.line([tuple(x) for x in project(np.array([[a,0,-1],[a,0,1]]))],fill=(225,230,223),width=1);d.line([tuple(x) for x in project(np.array([[-1,0,a],[1,0,a]]))],fill=(225,230,223),width=1)
 faces=[]
 for v,ix,tri,col in parts:
  posed=np.einsum('nij,nj->ni',M[ix],v)+xyz[ix];tv=posed[tri];norm=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12); visible=norm@camera>-.03;depth=tv.mean(1)@camera;shade=np.clip(.55+.45*(norm@light),.43,1.0);cols=np.clip(shade[:,None]*col*255,0,255).astype(int);proj=project(tv)
  for a in np.where(visible)[0]:faces.append((depth[a],proj[a],tuple(cols[a])))
 for _,vs,col in sorted(faces,key=lambda x:x[0]):d.polygon([tuple(v) for v in vs],fill=col)
 if 'contact_trajectory' in c:
  j=pack['source_rig']['joint_names'].index(c['contact_trajectory']['joint']);start=xyz[j];tip=start+M[j]@np.array(c['contact_trajectory']['contact_offset_joint_local_m']);x1,y1=project(start);x2,y2=project(tip);d.line((x1,y1,x2,y2),fill=(216,111,33),width=3);d.ellipse((x2-4,y2-4,x2+4,y2+4),fill=(242,172,58),outline=(114,66,23),width=1)
 d.rectangle((5,H-25,W-6,H-5),fill=(245,246,242));d.text((9,H-24),f'{t:.3f}s  {caption}',font=font(12),fill=(46,58,52));return im
# Primary newly authored clips; mirrored derivatives shown separately.
selections={}
for c in pack['clips']:
 m=c['markers_s']; t1=m.get('windup_end',m.get('recoil_peak',m.get('lead_liftoff',.09)));t2=m.get('contact_peak',m.get('displacement_peak',m.get('lead_plant',m.get('weight_transfer',m.get('recovery_start',c['duration_s']/2))))); t3=max(t2,m.get('recovery_start',c['duration_s']*.75)); t3=max(t3,min(c['duration_s'],t2+(c['duration_s']-t2)*.55))
 selections[c['id']]=[(0,'start'),(t1,'anticipation / recoil'),(t2,'contact / displacement'),(t3,'recovery')]
# Show virtual actor-root path for moving evades in the stills; not simulation.
# Posed views remain root-relative as stored, paths are separately documented.
for filename,selected,subtitle in [('motion_contact.jpg',pack['clips'][:12],'New primary motions; exact skin evaluated at authored markers; orange = nominal fist point'),('mirror_contact.jpg',pack['clips'][12:],'Derived mirrored guard and actions; use mirrored stance or explicit runtime blend')]:
 margin=18;label=185;header=72;sheet=Image.new('RGB',(margin*2+label+4*W,header+len(selected)*(H+7)+18),(229,233,229));d=ImageDraw.Draw(sheet);d.text((margin,10),'ART-007 | DIRECTIONAL COMBAT MOTION',font=font(25,True),fill=(30,44,38));d.text((margin,44),subtitle,font=font(13),fill=(54,72,63))
 for i,c in enumerate(selected):
  y=header+i*(H+7);d.text((margin,y+16),c['id'].replace('_',' ').upper(),font=font(14,True),fill=(35,49,43));d.text((margin,y+40),f"{c['duration_s']:.3f} s",font=font(13),fill=(58,74,65))
  for k,(t,caption) in enumerate(selections[c['id']]):sheet.paste(render(c,t,caption),(margin+label+k*W,y))
 sheet.save(out/filename,quality=85,optimize=True)
