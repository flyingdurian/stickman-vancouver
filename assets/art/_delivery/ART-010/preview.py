"""Actual mesh reimport and FK pose previews, no gameplay rendering. Run prior_repo output_repo."""
import sys,json,struct,math,subprocess
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.spatial.transform import Rotation,Slerp
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);O=Path(sys.argv[2]);E=O/'assets/art/_delivery/ART-010';A=O/'assets/art/characters';pack=json.loads((A/'motion/ART-010/ART-010_motion.json').read_text());vm=json.loads((A/'ART-010/ART-010_visual_map.json').read_text());clips={c['id']:c for c in pack['clips']};rig=pack['source_rig'];rest=np.array(rig['rest_local_translation_m']);parents=rig['parents'];rw=rest.copy();I={n:i for i,n in enumerate(rig['joint_names'])}
for i,p in enumerate(parents):
 if p>=0:rw[i]+=rw[p]
def srgb(c):
 c=np.array(c,float);c=c/255 if c.max()>1 else c;return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def skin(p):
 data=p.read_bytes();n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n]);b=data[28+n:]
 def read(k):
  a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
 parts=[]
 for pr in g['meshes'][0]['primitives']:
  a=pr['attributes'];ix=read(a['JOINTS_0'])[:,0].astype(int);v=read(a['POSITION'])-rw[ix];tri=read(pr['indices']).reshape(-1,3);col=srgb(g['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]);parts.append((v,ix,tri,col))
 return parts
runner=skin(D/'assets/art/characters/ART-009/rain_runner.glb');dock=skin(D/'assets/art/characters/ART-009/dock_jacket.glb')
assets={}
for rec in vm['assets']:
 p=O/rec['path'];s=tm.load(p,force='scene',process=False);parts=[]
 for node in s.graph.nodes_geometry:
  T,n=s.graph.get(node);m=s.geometry[n];v=tm.transform_points(m.vertices,T);col=srgb(m.visual.material.baseColorFactor[:3]);parts.append((v,np.full(len(v),I[rec['joint']],int),m.faces,col))
 assets[p.stem]=parts
# source rest or actual interpolated motion

def pose(c,t):
 f=c['frames'];times=np.array([a['t'] for a in f]);q=np.array([a['q'] for a in f]);p=np.array([np.interp(t,times,np.array([a['p'] for a in f])[:,i]) for i in range(3)]);local=np.array([Slerp(times,Rotation.from_quat(q[:,i]))([t]).as_matrix()[0] for i in range(18)]);xyz=np.zeros((18,3));M=np.zeros((18,3,3))
 for i,pa in enumerate(parents):
  tr=p if i==1 else rest[i];xyz[i]=tr if pa<0 else xyz[pa]+M[pa]@tr;M[i]=local[i] if pa<0 else M[pa]@local[i]
 return xyz,M
font=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def render(parts,xyz,M,W,H,view=(1.3,.35,4),scale=None,center=None):
 cam=np.array(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,1,0],cam);right/=np.linalg.norm(right);up=np.cross(cam,right);light=np.array([-.3,.9,.6]);light/=np.linalg.norm(light);im=Image.new('RGB',(W,H),(233,238,235));dr=ImageDraw.Draw(im);pos=[]
 for v,ix,tri,col in parts:
  pv=np.einsum('nij,nj->ni',M[ix],v)+xyz[ix];pos.append((pv,tri,col))
 if center is None:
  p=np.concatenate([v for v,_,_ in pos]);proj=np.stack([p@right,p@up],axis=1);center=(proj.min(0)+proj.max(0))/2;ext=proj.max(0)-proj.min(0);scale=min(W*.84/max(ext[0],1e-4),H*.84/max(ext[1],1e-4)) if scale is None else scale
 else:center=np.array([np.dot(center,right),np.dot(center,up)])
 faces=[]
 for v,tri,col in pos:
  tv=v[tri];norm=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12);depth=tv.mean(1)@cam;shade=np.clip(.56+.44*(norm@light),.36,1);cols=np.clip(shade[:,None]*col*255,0,255).astype(int);pr=np.stack([W/2+scale*(tv@right-center[0]),H/2-scale*(tv@up-center[1])],axis=-1)
  for a in np.where(norm@cam>-.03)[0]:faces.append((depth[a],pr[a],tuple(cols[a])))
 for _,v,c in sorted(faces,key=lambda x:x[0]):dr.polygon([tuple(x) for x in v],fill=c)
 return im
idM=np.tile(np.eye(3),(18,1,1));zero=np.zeros((18,3));ready=json.loads((D/'assets/art/characters/motion/ART-005_motion.json').read_text())['clips'][0];xyz,M=pose(ready,0)
def sheet(title,sub,items,cols,w,h,out):
 rows=math.ceil(len(items)/cols);im=Image.new('RGB',(cols*w,70+rows*h),(216,226,224));dr=ImageDraw.Draw(im);dr.text((15,8),title,font=font(25,True),fill=(31,47,49));dr.text((15,42),sub,font=font(14),fill=(46,63,64))
 for i,(label,im0) in enumerate(items):x=(i%cols)*w;y=70+i//cols*h;im.paste(im0,(x+3,y+3));dr.text((x+9,y+h-23),label,font=font(15,True),fill=(40,56,56))
 im.save(E/out,quality=87,optimize=True)
items=[]
for k in ['canvas_cap','padded_vest','breakwater_vest','grip_boot_L','puff_paddle','spring_slapper','aurora_blade','pulse_orb','showboat_crown_cap','rebound_boot_L','foam_bopper']:
 items.append((k.replace('_',' ').title(),render(assets[k],zero,idM,277,209,(2,.8,4))))
sheet('ART-010 | Equipment silhouettes','Original actual GLBs • common / uncommon / rare / epic / legendary • two staged energy props',items,4,283,242,'equipment_contact.jpg')
items=[]
for k in ['brace','rebound','showboat','startled','focused']:
 # same head on original prototype with surface-conformal replacement features; use skin color match for Rain Runner
 h=[(v,ix,tr[(ix[tr]==5).all(1)],c) for v,ix,tr,c in runner if np.any((ix[tr]==5).all(1))];h=[(v,ix,tr,c) for v,ix,tr,c in h if len(tr)];# isolate head vertices for extent/renderer with explicit centre
 h+=assets['face_'+k];items.append((k.title(),render(h,rw,idM,235,213,(.25,.05,4),scale=385,center=rw[5]+[0,0,.055])))
sheet('ART-010 | Expression identities','Same ART-009 head and rig • exclusive fitted face covers • actual imported geometry',items,5,241,246,'face_contact.jpg')
# Full-body fitted samples; no arbitrary-pose collision acceptance.
items=[]
for label,model,gear in [('Canvas / Padded',runner,['canvas_cap','padded_vest','grip_boot_L','grip_boot_R','face_focused']),('Breakwater / Puff',dock,['breakwater_vest','puff_paddle','grip_boot_L','grip_boot_R','face_brace']),('Legendary Spring',runner,['showboat_crown_cap','spring_slapper','face_showboat'])]:
 extras=sum([assets[x] for x in gear],[]);skincol=srgb([int('C9A47F'[i:i+2],16)/255 for i in (0,2,4)]) if model is dock else srgb([int('D8C6AA'[i:i+2],16)/255 for i in (0,2,4)]);covercol=srgb([int('D8C6AA'[i:i+2],16)/255 for i in (0,2,4)]);extras=[(v,ix,tr,skincol if np.max(abs(c-covercol))<.005 and np.all(ix==5) else c) for v,ix,tr,c in extras];parts=model+extras;items.append((label,render(parts,xyz,M,289,309,(1,.2,4),scale=160,center=[0,.85,0])))
sheet('ART-010 | Equipped prototype fit','Exact ART-009 visual shells; ART-005 guard pose; no live gameplay',items,3,295,342,'equipped_contact.jpg')
rows=[('sprint',[0,.14,.28,.42]),('fight_step_R',[0,.13,.31,.51]),('charge_R',[0,.28,.35,.61]),('spin_R',[.18,.30,.46,.62]),('throw_R',[0,.25,.34,.60]),('shoulder_rush_R',[0,.18,.38,.65]),('showboat_burst_R',[0,.54,.645,.91])];items=[]
for name,times in rows:
 for t in times:
  xyz,M=pose(clips[name],t);items.append((f'{name} {t:.2f}s',render(runner,xyz,M,242,228,(1.5,.25,3),scale=121,center=[0,.84,0])))
sheet('ART-010 | Authored combat motion','Exact imported skin + actual interpolated pose samples • fixed framing • no physics simulation',items,4,248,260,'motion_contact.jpg')
# 24 fps offline comparison of actual sprint and spin/charge/throw poses.
W,H=320,300;fps=24;out=E/'motion_preview.mp4';proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','26','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
for name,repeat in [('sprint',3),('charge_prepare_R',1),('charge_R',1),('spin_R',1),('throw_R',1)]:
 c=clips[name];d=c['duration_s']
 for i in range(math.ceil(d*fps*repeat)):
  t=(i/fps)%d if repeat>1 else min(d,i/fps);xyz,M=pose(c,t);im=render(runner,xyz,M,W,H,(1.5,.25,3),scale=158,center=[0,.85,0]);dr=ImageDraw.Draw(im);dr.rectangle((0,0,W,25),fill=(216,226,224));dr.text((7,5),f'{name} | {t:.3f}s • offline',font=font(12,True),fill=(30,48,48));proc.stdin.write(im.tobytes())
proc.stdin.close();assert proc.wait()==0
