"""Independent raw GLB / authored animation checks. Offline only, no runtime physics."""
import sys,json,struct,hashlib,math
from pathlib import Path
import numpy as np,trimesh
from scipy.spatial.transform import Rotation,Slerp
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art/characters';E=O/'assets/art/_delivery/ART-009';mp=json.loads((A/'ART-009/prototype_map.json').read_text()); motion=json.loads((A/'motion/ART-009/ART-009_motion.json').read_text());bind=json.loads((A/'motion/ART-009/ART-009_action_map.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(v,n):checks.append({'check':n,'pass':bool(v)})
def read_glb(p):
 b=p.read_bytes();magic,ver,length=struct.unpack_from('<III',b);assert magic==0x46546c67 and ver==2 and length==len(b);n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);buf=b[28+n:];return g,buf

def acc(g,b,k):
 a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*c,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
base=D/mp['source_rig']['path'];g,b=read_glb(base);names=motion['source_rig']['joint_names'];rest=np.array(motion['source_rig']['rest_local_translation_m']);parents=motion['source_rig']['parents'];world=rest.copy();I={n:i for i,n in enumerate(names)}
for i,p in enumerate(parents):
 if p>=0:world[i]+=world[p]
orig_ib=acc(g,b,g['skins'][0]['inverseBindMatrices']);models={}
for row in [{'id':'ART001','path':str(base.relative_to(D)),'sha256':sha(base)}]+mp['looks']:
 root=D if row['id']=='ART001' else O;p=root/row['path'];gg,bb=read_glb(p);ss=gg['skins'][0];nodes=gg['nodes'];tag=row['id'];ck(sha(p)==row['sha256'],tag+' checksum');ck([nodes[i]['name'] for i in ss['joints']]==names,tag+' exact joints');ck(np.allclose([nodes[i]['translation'] for i in ss['joints']],rest,atol=1e-7),tag+' exact rest translations');ck(all(nodes[i].get('rotation',[0,0,0,1])==[0,0,0,1] for i in ss['joints']),tag+' rest orientation');ck(np.array_equal(acc(gg,bb,ss['inverseBindMatrices']),orig_ib),tag+' inverse bind identical');ck(all(nodes[i].get('children',[])==g['nodes'][i].get('children',[]) for i in ss['joints']),tag+' hierarchy identical');parts=[];tri=0
 for pr in gg['meshes'][0]['primitives']:
  a=pr['attributes'];ix=acc(gg,bb,a['JOINTS_0'])[:,0].astype(int);w=acc(gg,bb,a['WEIGHTS_0']);v=acc(gg,bb,a['POSITION']);f=acc(gg,bb,pr['indices']).reshape(-1,3);tri+=len(f);ck(np.all(w[:,0]==1) and np.all(w[:,1:]==0) and np.all((ix>=0)&(ix<18)),tag+' valid rigid weights');ck(np.isfinite(v).all() and f.max()<len(v),tag+' mesh index/finite');parts.append((v-world[ix],ix,f))
 models[tag]=parts;vs=np.concatenate([v+world[ix] for v,ix,_ in parts]);ck(abs(vs[:,1].min())<1e-5 and abs(vs[:,1].max()-1.75)<1e-5,tag+' ground and height');s=trimesh.load(p,force='scene',process=False);ck(np.isfinite(s.bounds).all() and len(s.geometry)>0,tag+' independent mesh reimport');
 if tag!='ART001':ck(tri==row['triangles'] and tri<=15000 and len(gg['materials'])<=8,tag+' LOD0 budget')
# Source dependency pin and exact lookup.
allc={c['id']:c for c in motion['clips']};newids=set(allc)
for p in bind['source_motion_files']:
 f=D/p['path'];ck(sha(f)==p['sha256'],p['path']+' checksum');allc.update({c['id']:c for c in json.loads(f.read_text())['clips']})
for action,opts in bind['action_bindings'].items():ck(all(x['clip'] in allc for x in opts),action+' clip resolution')

def sample(c,t):
 fr=c['frames'];ts=np.array([f['t'] for f in fr]);i=max(0,min(len(ts)-2,np.searchsorted(ts,t,side='right')-1));a,b=fr[i],fr[i+1];u=np.clip((t-ts[i])/(ts[i+1]-ts[i]),0,1);q=np.stack([Slerp([0,1],Rotation.from_quat([a['q'][j],b['q'][j]]))([u]).as_quat()[0] for j in range(18)]);p=np.array(a['p'])*(1-u)+np.array(b['p'])*u;xyz=np.zeros((18,3));M=np.zeros((18,3,3));local=Rotation.from_quat(q).as_matrix()
 for j,pa in enumerate(parents):
  tr=p if j==1 else rest[j];xyz[j]=tr if pa<0 else xyz[pa]+M[pa]@tr;M[j]=local[j] if pa<0 else M[pa]@local[j]
 return xyz,M
metrics={}
for name,rec in bind['clip_adapters'].items():
 c=allc[name];d=c['duration_s'];ts=np.array([f['t'] for f in c['frames']]);q=np.array([f['q'] for f in c['frames']]);ck(ts[0]==0 and abs(ts[-1]-d)<1e-6 and np.all(np.diff(ts)>0),name+' timeline');ck(np.isfinite(q).all() and np.max(abs(np.linalg.norm(q,axis=-1)-1))<1e-5,name+' quaternion norms');ck(all(0<=x<=d+1e-7 for x in rec['markers_s'].values()),name+' marker bounds');root=np.array(rec['cumulative_root_samples_s_m']);ck(root[0,0]==0 and abs(root[-1,0]-d)<1e-6 and np.all(np.diff(root[:,0])>0),name+' root timeline');m=rec['markers_s'];rt=lambda t:np.array([np.interp(t,root[:,0],root[:,i]) for i in (1,2,3)]);samples=sorted(set([0.,d,*np.arange(0,d,1/120),*m.values(),*[t for intervals in rec['support_foot_intervals_s'].values() for z in intervals for t in z]]));positions=[];rots=[];minys={k:9 for k in models};drift=0.;maxsole=0.;lengtherr=0.
 for t in samples:
  xyz,M=sample(c,t);positions.append(xyz+rt(t));rots.append(M)
  for j,pa in enumerate(parents):
   if pa>=0 and j!=1:lengtherr=max(lengtherr,abs(np.linalg.norm(xyz[j]-xyz[pa])-np.linalg.norm(rest[j])))
  # for new attack clips independently verify actual original/new skin ground clearance
  if name in newids:
   for k,parts in models.items():
    for v,ix,_ in parts:vv=np.einsum('nij,nj->ni',M[ix],v)+xyz[ix];minys[k]=min(minys[k],float(vv[:,1].min()))
 pos=np.array(positions);tarr=np.array(samples)
 for foot,intervals in rec['support_foot_intervals_s'].items():
  for a,b in intervals:
   vv=pos[(tarr>=a-1e-7)&(tarr<=b+1e-7),I[foot]];drift=max(drift,float(np.max(np.linalg.norm(vv-vv[0],axis=1))))
 ck(lengtherr<1e-7,name+' limb lengths');ck(drift<=.0355,name+' plant drift under 35.5mm');
 if 'contact_start' in m:
  rs=np.array([rt(t) for t in samples if m['contact_start']<=t<=m['contact_end']]);ck(np.max(np.linalg.norm(rs-rs[0],axis=1))<1e-8,name+' zero active root');ck(np.linalg.norm(root[-1,1:]-root[0,1:])<=.22+1e-6,name+' bounded attack step');ck(m['contact_start']<=m['contact_peak']<=m['contact_end']<=m['recovery_start']<=m['chain_open']<=d,name+' ordered markers')
 if name in newids:
  ck(min(minys.values())>=-.012,name+' all three skins floor tolerance');tr=c['contact_trajectory'];j=I[tr['joint']];offset=np.array(tr['contact_offset_joint_local_m']);peak=m['contact_peak'];xyz,M=sample(c,peak);tip=xyz[j]+M[j]@offset;row=next(x for x in tr['samples'] if abs(x[0]-peak)<1e-8);ck(np.allclose(row[4:],tip,atol=2e-6),name+' FK peak contact parity');ck(np.allclose(c['frames'][0]['p'],c['frames'][-1]['p'],atol=1e-6) and np.allclose(abs(np.sum(q[0]*q[-1],axis=1)),1,atol=2e-6),name+' exact ready endpoint');metrics[name]={'max_plant_drift_m':drift,'min_skin_y_m':minys,'peak_contact_m':tip.tolist(),'root_end_m':root[-1,1:].tolist()}
 else:metrics[name]={'max_plant_drift_m':drift,'root_end_m':root[-1,1:].tolist()}
for side in ('L','R'):
 high=metrics['high_kick_'+side]['peak_contact_m'][1];c=allc['standing_kick' if side=='R' else 'standing_kick_L'];t=c['markers_s']['contact_peak'];tr=c['contact_trajectory'];low=next(r for r in tr['samples'] if abs(r[0]-t)<1e-8)[5];ck(high>low+.35,'high kick '+side+' > low peak +.35m')
report={'passed':sum(x['pass'] for x in checks),'total':len(checks),'failures':[x for x in checks if not x['pass']],'checks':checks,'metrics':metrics,'limits':'Offline reimport and FK only; no runtime animation, collision authority, physical launch, fit of arbitrary equipment, FPS or creative acceptance.'};(E/'validation.json').write_text(json.dumps(report,indent=2));print(report['passed'],report['total'],report['failures']);print({n:metrics[n] for n in newids});assert report['passed']==report['total']
