"""Independent ART-005 animation verifier; numpy/scipy/trimesh. Usage: validate.py BASE_GLB DELIVERY_ROOT."""
import sys, pathlib, json, struct, hashlib, math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
import trimesh
P=pathlib.Path; base=P(sys.argv[1]); root=P(sys.argv[2]); out=root/'assets/art/_delivery/ART-005'; motion=root/'assets/art/characters/motion'; pack=json.loads((motion/'ART-005_motion.json').read_text()); checks={}; reports={}
def ck(name,value):checks[name]=bool(value)
def glb(p):
 b=p.read_bytes(); magic,ver,total=struct.unpack_from('<III',b); n,t=struct.unpack_from('<II',b,12); j=json.loads(b[20:20+n]); bn,bt=struct.unpack_from('<II',b,20+n); assert (magic,ver,total,t,bt)==(0x46546c67,2,len(b),0x4e4f534a,0x004e4942);return j,b[28+n:28+n+bn]
def read(j,b,k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];d={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; assert v.get('byteOffset',0)+a.get('byteOffset',0)+np.dtype(d).itemsize*a['count']*n<=len(b);return np.frombuffer(b,dtype=d,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
s,b=glb(base); g,gb=glb(motion/'ART-005_animated_reference.glb'); r=pack['source_rig']; names=r['joint_names']; rest=np.array(r['rest_local_translation_m']); parents=r['parents'];
ck('exact_source_sha256',hashlib.sha256(base.read_bytes()).hexdigest()==r['sha256']=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31');ck('exact_source_scene_and_skin',all(s[k]==g[k] for k in ['scene','scenes','nodes','meshes','materials','skins']));ck('exact_source_buffer_prefix',gb[:len(b)]==b);ck('source_accessors_preserved',g['accessors'][:len(s['accessors'])]==s['accessors']);ck('18_joint_names',[s['nodes'][i]['name'] for i in s['skins'][0]['joints']]==names and len(names)==18);ck('rest_translations_match',np.allclose(rest,[s['nodes'][i]['translation'] for i in range(18)]));ck('parent_graph_matches',all(i in s['nodes'][p].get('children',[]) for i,p in enumerate(parents) if p>=0));ck('reimport_geometry_trimesh',len(trimesh.load(motion/'ART-005_animated_reference.glb',force='scene').geometry)>0);ck('eight_named_clips',[x['id'] for x in pack['clips']]==[a['name'] for a in g['animations']] and len(g['animations'])==8)
rest_world=rest.copy()
for i,p in enumerate(parents):
 if p>=0:rest_world[i]+=rest_world[p]
parts=[]
for pr in s['meshes'][0]['primitives']:
 a=pr['attributes']; ix=read(s,b,a['JOINTS_0'])[:,0].astype(int); vv=read(s,b,a['POSITION']).astype(float)-rest_world[ix]; parts.append((vv,ix))
V=np.concatenate([v for v,i in parts]); IX=np.concatenate([i for v,i in parts]); ready=None
for c,a in zip(pack['clips'],g['animations']):
 name=c['id'];fr=c['frames']; t=np.array([f['t'] for f in fr]); q=np.array([f['q'] for f in fr]); p=np.array([f['p'] for f in fr]); duration=c['duration_s'];prefix=name+':'
 ck(prefix+'time_monotonic',t[0]==0 and t[-1]==duration and np.all(np.diff(t)>0));ck(prefix+'finite',np.isfinite(q).all() and np.isfinite(p).all());ck(prefix+'unit_quaternions',np.max(abs(np.linalg.norm(q,axis=2)-1))<1e-6);ck(prefix+'sign_continuity',np.min(np.sum(q[1:]*q[:-1],axis=2))>=-1e-6);ck(prefix+'root_fixed',np.allclose(q[:,0],[0,0,0,1]));ck(prefix+'markers_present',all(np.min(abs(t-v))<1e-7 and 0<=v<=duration for v in c['markers_s'].values()));ck(prefix+'nineteen_channels',len(a['channels'])==19 and {(x['target']['node'],x['target']['path']) for x in a['channels']}=={(1,'translation')}|{(i,'rotation') for i in range(18)});
 for channel in a['channels']:
  target=channel['target']; sampler=a['samplers'][channel['sampler']]; key=target['path']; node=target['node']; values=read(g,gb,sampler['output']); expected=p if key=='translation' else q[:,node];ck(prefix+key+str(node)+'_glb_matches_json',np.max(abs(values-expected))<2e-6 and np.max(abs(read(g,gb,sampler['input'])[:,0]-t))<1e-6)
 if c['loop']:ck(prefix+'loop_pose_continuity',np.max(abs(p[0]-p[-1]))<1e-6 and np.min(abs(np.sum(q[0]*q[-1],axis=1)))>1-1e-6)
 if name=='ready_guard':ready=(p[0],q[0]);
 if name in ['light_swing','heavy_swing','stagger','get_up_back']:ck(prefix+'ready_exit_match',np.max(abs(p[-1]-ready[0]))<1e-6 and np.min(abs(np.sum(q[-1]*ready[1],axis=1)))>1-1e-6)
 # Independently evaluate 120 Hz interpolated poses including all exact marker samples.
 ts=np.unique(np.r_[np.arange(0,duration,1/120),t]);ts=ts[ts<=duration]; Q=np.stack([Slerp(t,Rotation.from_quat(q[:,i]))(ts).as_matrix() for i in range(18)],axis=1); PEL=np.stack([np.interp(ts,t,p[:,i]) for i in range(3)],axis=-1); n=len(ts); xyz=np.zeros((n,18,3)); mat=np.zeros((n,18,3,3)); lengtherr=0
 for i,pa in enumerate(parents):
  trans=PEL if i==1 else np.broadcast_to(rest[i],(n,3));xyz[:,i]=trans if pa<0 else xyz[:,pa]+np.einsum('nij,nj->ni',mat[:,pa],trans);mat[:,i]=Q[:,i] if pa<0 else mat[:,pa]@Q[:,i]
  if i>1:lengtherr=max(lengtherr,float(np.max(abs(np.linalg.norm(xyz[:,i]-xyz[:,pa],axis=1)-np.linalg.norm(rest[i])))))
 low=np.full(n,100.); high=np.full(n,-100.); soles={};
 for i in range(18):
  v=V[IX==i];
  if not len(v):continue
  posed=np.einsum('nij,kj->nki',mat[:,i],v)+xyz[:,i,None,:];low=np.minimum(low,posed[:,:,1].min(1));high=np.maximum(high,posed[:,:,1].max(1));
  if i in [14,17]:soles[i]=posed[:,:,1].min(1)
 ck(prefix+'bone_lengths_constant',lengtherr<1e-6);ck(prefix+'floor_clearance_interpolated',low.min()>-.025);ck(prefix+'bounded_skin_height',high.max()<2.15); angular_step=float(np.max(np.degrees(2*np.arccos(np.clip(abs(np.sum(q[1:]*q[:-1],axis=2)),0,1)))));ck(prefix+'no_large_single_key_rotation_jump',angular_step<75);report={'max_local_rotation_step_deg':angular_step,'sample_count_120hz_plus_markers':n,'minimum_skin_y_m':float(low.min()),'max_skin_y_m':float(high.max()),'max_bone_length_error_m':lengtherr}
 if c.get('locomotion'):
  d=c['locomotion']; errors=[]; drift=[]
  for i,offset in [(14,0),(17,.5)]:
   phase=(ts/duration+offset)%1; mask=phase<d['stance_fraction']-1e-7;errors.append(float(np.max(abs(soles[i][mask]))));expected=d['reference_speed_mps']*duration*(d['stance_fraction']/2-phase[mask]);drift.append(float(np.max(abs(xyz[mask,i,2]-expected))))
  report.update(max_plant_sole_error_m=max(errors),max_reference_plant_z_error_m=max(drift));ck(prefix+'plant_height',max(errors)<.025);ck(prefix+'reference_stride_drift',max(drift)<.025)
 if name in ['ready_guard','ready_loose','light_swing','heavy_swing']:
  planted=max(float(np.max(np.linalg.norm(xyz[:,i]-xyz[0,i],axis=1))) for i in [14,17]);report['max_stationary_ankle_drift_m']=planted;ck(prefix+'stationary_foot_drift',planted<.025)
 if 'contact_trajectory' in c:
  ti=np.array(c['contact_trajectory']['samples']);ix=[np.where(abs(ts-v)<1e-9)[0][0] for v in ti[:,0]];tip=xyz[:,11]+np.einsum('nij,j->ni',mat[:,11],[0,0,.27]);err=max(np.max(abs(ti[:,1:4]-xyz[ix,11])),np.max(abs(ti[:,4:]-tip[ix])));ck(prefix+'contact_FK_agreement',err<2e-5); m=c['markers_s'];ck(prefix+'contact_order',0<m['contact_start']<m['contact_peak']<m['contact_end']<duration);win=(ts>=m['contact_start'])&(ts<=m['contact_end']);peak=int(np.argmin(abs(ts-m['contact_peak'])));report.update(tip_FK_max_error_m=float(err),tip_peak_xyz_m=tip[peak].tolist(),tip_max_forward_contact_m=float(tip[win,2].max()),tip_max_height_m=float(tip[:,1].max()),tip_min_z_m=float(tip[:,2].min()),tip_max_x_m=float(tip[:,0].max()),tip_travel_m=float(np.linalg.norm(np.diff(tip,axis=0),axis=1).sum()));ck(prefix+'peak_forward_readability',tip[peak,2]>.75 and tip[win,2].max()>.8);ck(prefix+'window_forward_of_windup',m['windup_end']<m['contact_start'] and tip[win,2].min()>.50)
 reports[name]=report
l=reports['light_swing'];h=reports['heavy_swing'];ck('distinct_heavy_raised_anticipation',h['tip_max_height_m']-l['tip_max_height_m']>.3);ck('distinct_heavy_backswing',l['tip_min_z_m']-h['tip_min_z_m']>.45);ck('distinct_heavy_followthrough',h['tip_max_x_m']-l['tip_max_x_m']>.2);ck('distinct_heavy_arc_travel',h['tip_travel_m']>l['tip_travel_m']*1.35)
report={'validation_scope':'Offline source GLB identity, independent trimesh geometry load, animation channel and accessor parity, SciPy interpolated FK and actual rigid-skinned vertices; no Godot/runtime/creative acceptance.','passed':sum(checks.values()),'total':len(checks),'failed':[k for k,v in checks.items() if not v],'checks':checks,'clip_metrics':reports};(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['passed','total','failed','clip_metrics']},indent=2));sys.exit(0 if all(checks.values()) else 1)
