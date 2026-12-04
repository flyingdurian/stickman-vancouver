"""Original ART-005 motion authoring/bake; Python 3, numpy, scipy. No engine code.
Usage: python build.py <exact ART-001 GLB> <output directory containing assets/art>.
All authored controls are root-relative artistic targets, not combat rules.
"""
import sys, json, struct, hashlib, math, pathlib, copy
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
from scipy.interpolate import PchipInterpolator
P=pathlib.Path
EXPECTED='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31'
BASE=P(sys.argv[1]); OUT=P(sys.argv[2]); MOT=OUT/'assets/art/characters/motion'; DEL=OUT/'assets/art/_delivery/ART-005'; MOT.mkdir(parents=True,exist_ok=True); DEL.mkdir(parents=True,exist_ok=True)
b=BASE.read_bytes(); assert hashlib.sha256(b).hexdigest()==EXPECTED
n=struct.unpack_from('<I',b,12)[0]; gltf=json.loads(b[20:20+n]); buf=b[28+n:]; J=gltf['skins'][0]['joints']; nodes=gltf['nodes']; names=[nodes[i]['name'] for i in J]; assert len(names)==18
I={name:i for i,name in enumerate(names)}; parents=[-1]*18
for i,node in enumerate(nodes[:18]):
 for ch in node.get('children',[]):
  if ch in J:parents[ch]=i
rest=np.array([nodes[i]['translation'] for i in J],float); restpos=rest.copy()
for i,p in enumerate(parents):
 if p>=0:restpos[i]+=restpos[p]
assert all(nodes[i].get('rotation',[0,0,0,1])==[0,0,0,1] for i in J)
def get(k):
 a=gltf['accessors'][k];v=gltf['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(buf,dtype=dt,count=a['count']*c,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
# Retain actual source geometry for foot lift and skin bounds, not proxy dimensions.
meshes=[]
for p in gltf['meshes'][0]['primitives']:
 a=p['attributes']; v=get(a['POSITION']).astype(float); ix=get(a['JOINTS_0'])[:,0].astype(int); assert np.allclose(get(a['WEIGHTS_0'])[:,0],1); meshes.append((v-restpos[ix],ix,get(p['indices']).reshape(-1,3),p['material']))
shoe={i:np.concatenate([v[ix==i] for v,ix,_,_ in meshes]) for i in (14,17)}
def norm(x):return np.asarray(x,float)/max(np.linalg.norm(x),1e-12)
def shortest(a,b):
 a=norm(a);b=norm(b); c=np.clip(np.dot(a,b),-1,1); axis=np.cross(a,b)
 if c>1-1e-10:return R.identity()
 if c< -1+1e-10:
  axis=np.cross(a,[1,0,0] if abs(a[0])<.8 else [0,1,0]);return R.from_rotvec(norm(axis)*np.pi)
 return R.from_rotvec(norm(axis)*math.acos(c))
def frame(axis,normal):
 u=norm(axis); n=norm(normal-u*np.dot(normal,u)); return np.column_stack([u,np.cross(n,u),n])
def orient(z,up=(0,1,0)):
 z=norm(z); up=np.asarray(up,float); x=np.cross(up,z)
 if np.linalg.norm(x)<.06:x=np.cross([1,0,0],z)
 x=norm(x); y=np.cross(z,x);return R.from_matrix(np.column_stack((x,y,z)))
def e(x):return R.from_euler('xyz',x,degrees=True)
def interp(rows,t):
 times=np.array([r[0] for r in rows]); vals=np.array([r[1] for r in rows],float)
 return PchipInterpolator(times,vals,axis=0)(t)
# Controls: pelvis xyz; pelvis,spine,chest,neck,head local xyz angles in degrees;
# L/R hand offsets from shoulder; L/R palm-forward; L/R foot targets xyz (y=sole lift), pitch.
def control(p=(0,.79,0),pr=(0,0,0),sp=(0,0,0),ch=(0,0,0),ne=(0,0,0),he=(0,0,0),lh=(.12,-.12,.29),rh=(-.15,-.17,.24),ld=(0,0,1),rd=(0,0,1),lf=(.18,0,.17),rf=(-.18,0,-.18),lp=0,rp=0):
 return np.array([*p,*pr,*sp,*ch,*ne,*he,*lh,*rh,*ld,*rd,*lf,*rf,lp,rp],float)
ready=control(p=(.025,.785,-.025),pr=(5,-8,3),sp=(4,9,-2),ch=(2,6,-1),ne=(-4,-6,0),he=(-4,-2,0),lh=(.13,-.09,.29),rh=(-.17,-.15,.25),lf=(.18,0,.15),rf=(-.18,0,-.17))
loose=control(p=(-.04,.795,.005),pr=(2,12,-4),sp=(2,-8,4),ch=(0,-5,2),he=(0,5,-2),lh=(.18,-.36,.08),rh=(-.19,-.32,.12),lf=(.16,0,.08),rf=(-.2,0,-.10))
# Preserve same ready endpoints for all strike/reaction clips. Contrasting silhouettes: compact horizontal snap vs broad raised wind-up and cross-body sweep.
light=[(0,ready),(.045,control(p=(.015,.775,-.045),pr=(3,-17,1),sp=(0,-8,0),ch=(2,-8,1),he=(0,20,0),lh=(.10,-.11,.30),rh=(-.23,-.10,.075),rd=(-.40,0,.92),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.085,control(p=(-.015,.775,-.04),pr=(4,-20,-2),sp=(3,-12,0),ch=(3,-6,1),he=(0,24,0),lh=(.10,-.12,.28),rh=(-.26,-.06,.02),rd=(-.55,.08,.84),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.145,control(p=(.04,.77,.06),pr=(8,22,3),sp=(8,14,-2),ch=(4,10,-2),he=(-8,-24,0),lh=(.16,-.17,.20),rh=(-.035,-.04,.455),rd=(.10,.02,1),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.205,control(p=(.065,.775,.07),pr=(6,30,5),sp=(7,18,0),ch=(2,12,-3),he=(-7,-32,0),lh=(.19,-.19,.12),rh=(.10,-.13,.40),rd=(.76,-.12,.65),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.265,control(p=(.04,.78,.035),pr=(5,15,4),sp=(5,8,-2),ch=(2,5,-1),he=(-5,-15,0),lh=(.12,-.12,.27),rh=(-.055,-.18,.29),rd=(.18,0,1),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.385,ready)]
heavy=[(0,ready),(.08,control(p=(-.055,.755,-.075),pr=(-4,-24,-7),sp=(-7,-12,-4),ch=(-4,-14,-3),he=(8,27,4),lh=(.17,-.08,.24),rh=(-.30,.17,-.11),rd=(-.5,.72,-.48),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.16,control(p=(-.08,.745,-.095),pr=(-7,-32,-8),sp=(-9,-19,-5),ch=(-5,-13,-4),he=(10,38,6),lh=(.22,-.10,.23),rh=(-.24,.29,-.16),rd=(-.15,.75,-.65),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.23,control(p=(.01,.765,.035),pr=(10,12,1),sp=(13,12,-4),ch=(8,10,-2),he=(-12,-16,0),lh=(.16,-.22,.17),rh=(-.12,.12,.40),rd=(-.16,.2,1),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.28,control(p=(.065,.735,.09),pr=(17,33,6),sp=(13,22,-4),ch=(10,18,-3),he=(-14,-30,0),lh=(.20,-.30,.09),rh=(.12,-.12,.40),rd=(.38,-.18,.90),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.34,control(p=(.09,.72,.08),pr=(18,44,10),sp=(15,20,1),ch=(9,17,1),he=(-12,-34,-2),lh=(.24,-.30,-.03),rh=(.29,-.23,.20),rd=(.95,-.30,.18),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.43,control(p=(.065,.745,.045),pr=(9,26,8),sp=(8,10,-2),ch=(5,8,-2),he=(-6,-20,0),lh=(.18,-.21,.19),rh=(.12,-.30,.21),rd=(.8,-.3,.5),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.53,control(p=(.035,.77,-.005),pr=(5,7,4),sp=(4,5,-2),ch=(2,5,-1),he=(-4,-7,0),lh=(.13,-.10,.28),rh=(-.12,-.18,.23),rd=(.1,0,1),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.62,ready)]
stagger=[(0,ready),(.055,control(p=(-.04,.76,-.09),pr=(-13,-10,-8),sp=(-18,-10,-6),ch=(-9,0,-4),he=(-18,10,-8),lh=(.28,.06,.15),rh=(-.30,.09,.10),rd=(-.4,.2,1),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.16,control(p=(-.07,.72,-.16),pr=(-17,-14,-12),sp=(-10,0,-6),ch=(-5,0,-4),he=(16,8,7),lh=(.27,-.12,.10),rh=(-.23,-.19,.24),lf=(.18,.035,-.02),rf=(-.22,0,-.39))),(.28,control(p=(-.035,.75,-.12),pr=(6,-4,-6),sp=(8,0,5),ch=(3,0,1),he=(-4,0,0),lh=(.15,-.13,.29),rh=(-.18,-.14,.27),lf=(.18,0,.04),rf=(-.22,0,-.39))),(.40,control(p=(.02,.765,-.05),pr=(8,-8,2),sp=(5,7,-2),ch=(2,4,-1),lh=(.13,-.1,.29),rh=(-.17,-.15,.25),lf=(.18,0,.15),rf=(-.20,.07,-.28))),(.56,ready)]
# Canonical back-down recovery: no teleport; lead aligns physics pose and blends to first usable key. Feet/hand support points are artistic, not ground solver.
recover=[(0,control(p=(0,.245,.05),pr=(-82,0,0),sp=(-5,0,0),ch=(-2,0,0),he=(8,0,0),lh=(.25,-.06,-.17),rh=(-.25,-.06,-.17),ld=(0,.2,1),rd=(0,.2,1),lf=(.20,0,.61),rf=(-.20,0,.60))),(.18,control(p=(0,.28,.03),pr=(-65,0,0),sp=(-5,0,0),ch=(0,0,0),he=(15,0,0),lh=(.28,-.12,-.12),rh=(-.28,-.12,-.12),lf=(.22,0,.57),rf=(-.21,0,.58))),(.38,control(p=(.04,.37,-.02),pr=(-30,0,8),sp=(5,-5,4),ch=(5,0,1),he=(5,0,-4),lh=(.26,-.26,-.10),rh=(-.23,-.30,-.10),lf=(.21,0,.45),rf=(-.19,0,.45))),(.58,control(p=(.05,.44,.015),pr=(25,-12,5),sp=(12,7,-2),ch=(5,5,0),he=(-18,5,0),lh=(.14,-.38,.09),rh=(-.18,-.34,.10),lf=(.21,0,.29),rf=(-.20,0,-.10))),(.83,control(p=(.04,.63,.01),pr=(22,-8,5),sp=(12,6,-2),ch=(2,5,-1),he=(-18,0,0),lh=(.16,-.27,.24),rh=(-.18,-.25,.21),lf=(.18,0,.15),rf=(-.18,0,-.17))), (1.14,ready)]
# Locomotion foot paths: in-place relative to root; virtual world travels +Z at reference speed.
def gait(t,d,speed,stance,run=False):
 ph=(t/d)%1; a=ph*2*np.pi; h=.745 if not run else .71
 # phase offset: body moves downward around load, upward at mid-stance/flight
 p=(.032*math.cos(a),h-(.019 if not run else .045)*math.cos(2*a),.012*math.sin(a))
 pr=(10 if run else 4, (8 if run else 5)*math.sin(a), -4*math.cos(a)); sp=(5 if run else 1,-pr[1]*.6,2*math.cos(a)); ch=(4 if run else 1,-pr[1]*.55,1.5*math.cos(a)); he=(-7 if run else -3,2*math.sin(a),-1.5*math.cos(a))
 def foot(q,side):
  v=speed*d; ext=v*stance/2; lift=0; pitch=0
  if q<stance:z=ext-v*q
  else:
   u=(q-stance)/(1-stance); L=1-stance; # hermite with endpoint tangent matching stance velocity
   z=(2*u**3-3*u*u+1)*(-ext)+(u**3-2*u*u+u)*(-v*L)+(-2*u**3+3*u*u)*ext+(u**3-u*u)*(-v*L)
   lift=(.19 if run else .115)*(math.sin(math.pi*u)**2);pitch=(22 if run else 15)*math.sin(2*math.pi*u)*math.sin(math.pi*u)
  return (side*(.15 if run else .145),lift,z),pitch
 lf,lp=foot(ph,1);rf,rp=foot((ph+.5)%1,-1)
 # contralateral arm swing, elbows more bent on run
 arm=(.21 if run else .14)*math.cos(a); lh=(.12,-.27 if run else -.37,-arm+(.14 if run else .08));rh=(-.12,-.27 if run else -.37,arm+(.14 if run else .08))
 return control(p,pr,sp,ch,(0,0,0),he,lh,rh,(0,.1,1),(0,.1,1),lf,rf,lp,rp)
# IK computes absolute joint orientations in rig coordinates. Rest translations and lengths remain fixed.
def pose(c):
 gp=np.zeros((18,3)); gr=[R.identity() for _ in names]; local=[R.identity() for _ in names]; trs=rest.copy(); trs[1]=c[:3]; reach=[]
 def apply(i,r):
  p=parents[i]; gp[i]=trs[i] if p<0 else gp[p]+gr[p].apply(trs[i]); local[i]=r;gr[i]=r if p<0 else gr[p]*r
 def setworld(i,r):apply(i,gr[parents[i]].inv()*r)
 apply(0,R.identity());
 for i in range(1,6):apply(i,e(c[3+3*(i-1):6+3*(i-1)]))
 def chain(i,j,k,target,pole,endrot):
  p=parents[i]; start=gp[p]+gr[p].apply(trs[i]); a=np.linalg.norm(rest[j]);b=np.linalg.norm(rest[k]); off=np.asarray(target)-start; dist=np.linalg.norm(off); d=np.clip(dist,abs(a-b)+.001,a+b-.001);reach.append(float(abs(dist-d))); direction=norm(off); pole=np.asarray(pole); perp=norm(pole-direction*np.dot(pole,direction));
  if np.linalg.norm(perp)<.5:perp=norm(np.cross(direction,[1,0,0] if abs(direction[0])<.9 else [0,1,0]))
  along=(a*a-b*b+d*d)/(2*d); bend=math.sqrt(max(0,a*a-along*along)); elbow=start+direction*along+perp*bend; end=start+direction*d
  # Use a stable bend-plane basis for both segments rather than independent shortest rotations,
  # which can twist at a near-antiparallel axis. The relative elbow/knee remains planar.
  n=norm(np.cross(direction,perp)); rn=norm(np.cross(rest[j],pole));
  setworld(i,R.from_matrix(frame(elbow-start,n)@frame(rest[j],rn).T));setworld(j,R.from_matrix(frame(end-elbow,n)@frame(rest[k],rn).T));setworld(k,endrot)
 for side,i,j,k,off,dr in [(1,6,7,8,c[18:21],c[24:27]),(-1,9,10,11,c[21:24],c[27:30])]:
  start=gp[3]+gr[3].apply(rest[i]); chain(i,j,k,start+off,[side*.85,-.5,-.75],orient(dr,(-side*.60,1,0)))
 for side,i,j,k,target,pitch in [(1,12,13,14,c[30:33],c[36]),(-1,15,16,17,c[33:36],c[37])]:
  endrot=e([pitch,0,0]); ankle=np.array(target);ankle[1]-=np.min(endrot.apply(shoe[k])[:,1]);chain(i,j,k,ankle,[side*.15,0,1],endrot)
 return trs,np.array([r.as_quat() for r in local]),gp,gr,reach

def skin(gp,gr):
 matrices=np.array([r.as_matrix() for r in gr]);return [np.einsum('nij,nj->ni',matrices[ix],v)+gp[ix] for v,ix,_,_ in meshes]
# Ready stance loops breathe and rock weight, both ends exact.
ready_a=ready.copy();ready_b=ready.copy();ready_b[:3]+=[-.035,-.013,.015];ready_b[6:9]+=[-2,-4,1];ready_b[18:24]+=[.015,.015,-.015,-.015,.018,.015]
loose_b=loose.copy();loose_b[:3]+=[.06,-.018,-.012];loose_b[9:12]+=[-1,5,3];loose_b[18:24]+=[.02,.025,.02,.015,-.025,-.02]
clipspec=[('ready_guard',1.6,True,lambda t:ready+(ready_b-ready)*.5*(1-math.cos(2*math.pi*t/1.6)),{'loop_start':0,'weight_transfer':.8,'loop_end':1.6},None),('ready_loose',1.8,True,lambda t:loose+(loose_b-loose)*.5*(1-math.cos(2*math.pi*t/1.8)),{'loop_start':0,'weight_transfer':.9,'loop_end':1.8},None),('walk',.9,True,lambda t:gait(t,.9,1.35,.56),{'left_plant':0,'right_plant':.45,'left_liftoff':.504,'right_liftoff':.054,'loop_end':.9},{'reference_speed_mps':1.35,'stance_fraction':.56}),('run',.64,True,lambda t:gait(t,.64,3.1,.40,True),{'left_plant':0,'right_plant':.32,'left_liftoff':.256,'right_liftoff':.576,'loop_end':.64},{'reference_speed_mps':3.1,'stance_fraction':.40}),('light_swing',.385,False,lambda t:interp(light,t),{'anticipation_start':0,'windup_end':.085,'forward_stroke_start':.085,'contact_start':.12,'contact_peak':.145,'contact_end':.205,'follow_through':.205,'recovery_start':.225,'ready':.385},None),('heavy_swing',.62,False,lambda t:interp(heavy,t),{'anticipation_start':0,'windup_end':.16,'forward_stroke_start':.16,'contact_start':.22,'contact_peak':.25,'contact_end':.31,'follow_through':.34,'recovery_start':.34,'ready':.62},None),('stagger',.56,False,lambda t:interp(stagger,t),{'impact_reaction':0,'recoil_peak':.055,'catch_step':.28,'recovery_step':.4,'ready':.56},None),('get_up_back',1.14,False,lambda t:interp(recover,t),{'physics_blend_target':0,'roll_up':.18,'seated_brace':.38,'crouch':.58,'rise':.83,'ready':1.14},None)]
# 30 Hz + precise authored markers; all joint rotations are absolute local transforms in source rest basis. No bone translations except pelvis.
clips=[]; metrics={}; preview={}
for name,d,loop,fn,markers,loc in clipspec:
 times=sorted(set([round(t,6) for t in np.arange(0,d,1/30)]+[d]+list(markers.values())))
 frames=[]; prev=None; min_y=10; max_clamp=0; plant_err=0; stance_range={}; tip=[]; bounds=[]
 for t in times:
  c=fn(t);tr,q,gp,gr,clamp=pose(c);max_clamp=max(max_clamp,*clamp)
  if prev is not None:q=np.where((np.sum(prev*q,axis=1)<0)[:,None],-q,q)
  prev=q.copy();
  vv=skin(gp,gr); allv=np.concatenate(vv);min_y=min(min_y,float(allv[:,1].min())); bounds.append([allv.min(0).tolist(),allv.max(0).tolist()]);
  feet=[float((gr[k].apply(shoe[k])+gp[k])[:,1].min()) for k in [14,17]];plant_err=max(plant_err,abs(feet[0]-c[31]),abs(feet[1]-c[34]));
  hand=gp[11];tool=hand+gr[11].apply([0,0,.27]); tip.append([t,*np.round(hand,6),*np.round(tool,6)]);
  frames.append({'t':t,'p':np.round(tr[1],6).tolist(),'q':np.round(q,7).tolist()})
  preview.setdefault(name,[]).append((t,gp,gr,allv))
 clip={'id':name,'duration_s':d,'loop':loop,'markers_s':markers,'frames':frames}
 if loc:clip['locomotion']=loc|{'foot_phase_offsets_cycles':{'foot_L':0,'foot_R':.5},'stride_distance_m':round(d*loc['reference_speed_mps'],6),'plant_convention':'virtual root advances at reference speed; feet travel backward at matching speed while planted'}
 if 'swing' in name:clip['contact_trajectory']={'space':'rig_root','hand':'hand_R','tool_tip_offset_hand_local_m':[0,0,.27],'columns':['time_s','hand_x','hand_y','hand_z','tip_x','tip_y','tip_z'],'samples':[list(map(float,x)) for x in tip]}
 metrics[name]={'frames':len(frames),'minimum_skin_y_m':min_y,'max_ik_target_clamp_m':max_clamp,'max_sole_target_error_m':plant_err,'bounds_m':[np.min([b[0] for b in bounds],axis=0).tolist(),np.max([b[1] for b in bounds],axis=0).tolist()]}; clips.append(clip)
 print(name,metrics[name])
pack={'request_id':'ART-005A','id_status':'proposed','version':'0.3','status':'delivered_offline_tested_pending_integration','source_rig':{'path':'assets/art/characters/stickman_base.glb','sha256':EXPECTED,'source_pr':4,'units':'metre','up_axis':'+Y','forward_axis':'+Z','joint_names':names,'parents':parents,'rest_local_translation_m':rest.tolist(),'rest_local_rotation_xyzw':[0,0,0,1],'rest_local_scale':[1,1,1]},'sample_rate_nominal_hz':30,'encoding':{'t':'seconds from clip start','p':'absolute pelvis local translation in metres (all other translations = source rest)','q':'18 absolute local xyzw quaternion rotations in joint_names order','interpolation':'linear pelvis translation, shortest-arc normalized quaternion slerp; never interpolate Euler angles','root':'fixed identity; external movement/physics owns entity root','contact':'art markers are timing hints only; tool tip nominal offset follows animated hand, no damage authority'},'provenance':'Original key pose targets and deterministic IK bake authored for STICKMAN: VANCOUVER. No third-party clips or motion capture. Intended project commercial redistribution.','clips':clips}
# Compact machine-readable JSON; use GLB clip library for standard import (unchanged source mesh/skin, separate file).
(MOT/'ART-005_motion.json').write_text(json.dumps(pack,separators=(',',':'),allow_nan=False)+'\n')
# Preserve exact original scene and skin. New accessors contain only time, pelvis translation and rotations.
g=copy.deepcopy(gltf); binary=bytearray(buf); g['animations']=[]
def append_accessor(a,typ):
 a=np.asarray(a,dtype='<f4'); off=len(binary);binary.extend(a.tobytes());vi=len(g['bufferViews']);g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes});idx=len(g['accessors']); obj={'bufferView':vi,'componentType':5126,'count':len(a),'type':typ};
 if typ=='SCALAR':obj.update(min=[float(a.min())],max=[float(a.max())]);
 g['accessors'].append(obj);return idx
for clip in clips:
 fr=clip['frames']; ti=append_accessor([f['t'] for f in fr],'SCALAR'); anim={'name':clip['id'],'samplers':[],'channels':[],'extras':{'loop':clip['loop'],'markers_s':clip['markers_s']}}
 def track(node,path,v,typ):
  a=append_accessor(v,typ); s=len(anim['samplers']);anim['samplers'].append({'input':ti,'output':a,'interpolation':'LINEAR'});anim['channels'].append({'sampler':s,'target':{'node':node,'path':path}})
 track(1,'translation',[f['p'] for f in fr],'VEC3')
 for i in range(18):
  vals=np.array([f['q'][i] for f in fr]);vals/=np.linalg.norm(vals,axis=1)[:,None];track(i,'rotation',vals,'VEC4')
 g['animations'].append(anim)
g['buffers'][0]['byteLength']=len(binary); raw=json.dumps(g,separators=(',',':')).encode();raw+=b' '*((-len(raw))%4);binary+=b'\x00'*((-len(binary))%4);glb=struct.pack('<III',0x46546c67,2,12+8+len(raw)+8+len(binary))+struct.pack('<II',len(raw),0x4e4f534a)+raw+struct.pack('<II',len(binary),0x004e4942)+binary
(MOT/'ART-005_animated_reference.glb').write_bytes(glb)
(DEL/'authoring_metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
