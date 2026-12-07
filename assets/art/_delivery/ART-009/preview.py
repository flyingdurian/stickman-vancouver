"""Render actual original/prototype skin vertices and authored joint transforms. Offline preview only."""
import sys,json,struct,subprocess,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);O=Path(sys.argv[2]);E=O/'assets/art/_delivery/ART-009';A=O/'assets/art/characters';pack=json.loads((A/'motion/ART-009/ART-009_motion.json').read_text());bind=json.loads((A/'motion/ART-009/ART-009_action_map.json').read_text());modelmap=json.loads((A/'ART-009/prototype_map.json').read_text());clips={c['id']:c for c in pack['clips']}
for r in bind['source_motion_files']:clips.update({c['id']:c for c in json.loads((D/r['path']).read_text())['clips']})
rest=np.array(pack['source_rig']['rest_local_translation_m']);parents=pack['source_rig']['parents'];restworld=rest.copy()
for i,p in enumerate(parents):
 if p>=0:restworld[i]+=restworld[p]
models=[]
for p in [D/modelmap['source_rig']['path']]+[O/x['path'] for x in modelmap['looks']]:
 data=p.read_bytes();n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n]);b=data[28+n:]
 def read(k):
  a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
 parts=[]
 for pr in g['meshes'][0]['primitives']:
  a=pr['attributes'];ix=read(a['JOINTS_0'])[:,0].astype(int);v=read(a['POSITION'])-restworld[ix];tri=read(pr['indices']).reshape(-1,3);col=np.array(g['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]);col=np.where(col<=.0031308,col*12.92,1.055*col**(1/2.4)-.055);parts.append((v,ix,tri,col))
 models.append(parts)
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
cam=np.array([1.5,.24,1.15]);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);light=np.array([.25,.85,.5]);light/=np.linalg.norm(light)

def pose(c,t):
 f=c['frames'];times=np.array([a['t'] for a in f]);q=np.array([a['q'] for a in f]);p=np.array([np.interp(t,times,np.array([a['p'] for a in f])[:,i]) for i in range(3)]);local=np.array([Slerp(times,Rotation.from_quat(q[:,i]))([t]).as_matrix()[0] for i in range(18)]);xyz=np.zeros((18,3));M=np.zeros((18,3,3))
 for i,pa in enumerate(parents):
  tr=p if i==1 else rest[i];xyz[i]=tr if pa<0 else xyz[pa]+M[pa]@tr;M[i]=local[i] if pa<0 else M[pa]@local[i]
 root=np.array(bind['clip_adapters'].get(c['id'],{}).get('cumulative_root_samples_s_m',[[0,0,0,0],[c['duration_s'],0,0,0]]));rr=np.array([np.interp(t,root[:,0],root[:,i]) for i in (1,2,3)]);return xyz+rr,M

def render(parts,xyz,M,W,H,caption='',zoom=1):
 scale=(H-38)/1.85*zoom;im=Image.new('RGB',(W,H),(237,241,237));dr=ImageDraw.Draw(im)
 def project(v):return np.stack([W/2+scale*(v@right),H-27-scale*(v@up)],axis=-1)
 for a in np.arange(-1,1.1,.25):
  for v in [np.array([[a,0,-1],[a,0,1]]),np.array([[-1,0,a],[1,0,a]])]:dr.line([tuple(x) for x in project(v)],fill=(219,227,221),width=1)
 faces=[]
 for v,ix,tri,col in parts:
  pv=np.einsum('nij,nj->ni',M[ix],v)+xyz[ix];tv=pv[tri];norm=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12);vis=norm@cam>-.02;depth=tv.mean(1)@cam;shade=np.clip(.53+.47*norm@light,.35,1);cols=np.clip(shade[:,None]*col*255,0,255).astype(int);pr=project(tv)
  for a in np.where(vis)[0]:faces.append((depth[a],pr[a],tuple(cols[a])))
 for _,v,c in sorted(faces,key=lambda x:x[0]):dr.polygon([tuple(x) for x in v],fill=c)
 dr.rectangle((0,H-24,W,H),fill=(223,230,224));dr.text((8,H-21),caption,font=font(12,True),fill=(36,52,45));return im
names=['ART-001 original','Rain Runner','Dock Jacket'];rows=[('ready_guard',0,'Ready stance'),('punch_R_head',.15,'Head punch contact'),('high_kick_R',.25,'High kick anticipation'),('high_kick_R',.38,'High kick contact'),('high_kick_R',.79,'Return to plant'),('step_heavy_R',.25,'Step-in heavy contact')];W,H=300,260;sheet=Image.new('RGB',(W*3,72+H*len(rows)),(220,228,222));d=ImageDraw.Draw(sheet);d.text((12,8),'ART-009 | Three looks, one skeleton',font=font(26,True),fill=(30,44,38));d.text((12,43),'Actual imported skin vertices • identical pose keys • original and two reversible prototypes',font=font(14),fill=(46,61,53))
for row,(name,t,label) in enumerate(rows):
 xyz,M=pose(clips[name],t)
 for i,parts in enumerate(models):sheet.paste(render(parts,xyz,M,W,H,names[i]+' | '+label),(W*i,72+H*row))
sheet.save(E/'prototype_motion_contact.jpg',quality=88,optimize=True)
# 24 fps offline mesh render; no game/physics capture. Same action, same camera, actual pose interpolation.
W,H=236,224;fps=24;vw=W*3;vh=H+32;out=E/'prototype_motion_preview.mp4';proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{vw}x{vh}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
for name in ['standing_kick','high_kick_R','step_heavy_R']:
 c=clips[name];duration=c['duration_s'];count=math.ceil((duration+.38)*fps)
 for k in range(count):
  t=min(duration,max(0,k/fps-.12));xyz,M=pose(c,t);frame=Image.new('RGB',(vw,vh),(221,228,223));dr=ImageDraw.Draw(frame);dr.text((8,7),f'{name.replace("_"," ").upper()} | {t:.3f}s | Offline mesh animation',font=font(14,True),fill=(34,51,42));
  for i,parts in enumerate(models):frame.paste(render(parts,xyz,M,W,H,names[i]),(i*W,32))
  proc.stdin.write(frame.tobytes())
proc.stdin.close();assert proc.wait()==0
print('preview',out.stat().st_size)
