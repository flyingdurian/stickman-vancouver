"""Render a contact sheet from actual ART-001 skin vertices evaluated using ART-006 local keys.
Usage: python preview.py BASE_GLB DELIVERY_ROOT. Requires numpy, scipy, Pillow.
"""
import sys, pathlib, json, struct, math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from PIL import Image,ImageDraw,ImageFont
P=pathlib.Path; base=P(sys.argv[1]); root=P(sys.argv[2]); out=root/'assets/art/_delivery/ART-006'; pack=json.loads((root/'assets/art/characters/motion/ART-006_motion.json').read_text()); data=base.read_bytes(); n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n]);b=data[28+n:];r=pack['source_rig'];rest=np.array(r['rest_local_translation_m']);parents=r['parents'];restworld=rest.copy()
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
selections={'standing_kick':[(0,'guard'),(.22,'windup'),(.31,'contact'),(.50,'recovery')],'grounded_kick':[(0,'guard'),(.25,'windup'),(.36,'contact'),(.56,'recovery')],'grounded_strike':[(0,'guard'),(.13,'windup'),(.36,'contact'),(.57,'recovery')],'limp_L':[(0,'L plant'),(.24,'L support'),(.516,'L lift'),(.8,'R support')],'limp_R':[(0,'R plant'),(.24,'R support'),(.516,'R lift'),(.8,'L support')]}
margin=20;label=180;header=84;sheet=Image.new('RGB',(margin*2+label+4*W,header+5*(H+7)+18),(229,233,229));d=ImageDraw.Draw(sheet);d.text((margin,12),'ART-006 | CONTACT & INJURED MOTION',font=font(27,True),fill=(30,44,38));d.text((margin,48),'Exact ART-001 skin evaluated at authored key times · orange = nominal contact point, not collision volume',font=font(15),fill=(54,72,63))
for i,c in enumerate(pack['clips']):
 y=header+i*(H+7);d.text((margin,y+16),c['id'].replace('_',' ').upper(),font=font(16,True),fill=(35,49,43));d.text((margin,y+40),f"{c['duration_s']:.3f} s | {'loop' if c['loop'] else 'one-shot'}",font=font(13),fill=(58,74,65))
 for k,(t,caption) in enumerate(selections[c['id']]):sheet.paste(render(c,t,caption),(margin+label+k*W,y))
sheet.save(out/'motion_contact.jpg',quality=87,optimize=True)
