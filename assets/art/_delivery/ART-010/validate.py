"""Independent ART-010 offline validation: reimport actual GLBs, FK at 120 Hz, source/face fit, markers, trajectories. No runtime claims."""
import sys,json,struct,hashlib,math
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.spatial.transform import Rotation as R,Slerp
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art/characters';E=O/'assets/art/_delivery/ART-010';base=D/'assets/art/characters/stickman_base.glb';pack=json.loads((A/'motion/ART-010/ART-010_motion.json').read_text());am=json.loads((A/'motion/ART-010/ART-010_action_map.json').read_text());vm=json.loads((A/'ART-010/ART-010_visual_map.json').read_text());checks=[];metrics={};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(k,b,detail=None):checks.append({'check':k,'pass':bool(b),'detail':detail})
r=pack['source_rig'];names=r['joint_names'];parents=r['parents'];rest=np.array(r['rest_local_translation_m']);rw=rest.copy();I={n:i for i,n in enumerate(names)}
for i,p in enumerate(parents):
 if p>=0:rw[i]+=rw[p]
ck('exact source rig',sha(base)==r['sha256'] and len(names)==18)
for s in am['source_motion_files']:ck('dependency '+s['path'],sha(D/s['path'])==s['sha256'])
# Parse exact source and prototype skin positions by joint, for independent FK and floor check.
def skinparts(p):
 data=p.read_bytes();n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n]);buf=data[28+n:]
 def get(k):
  a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(buf,dtype=dt,count=a['count']*c,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
 verts=[];ids=[];front=[]
 for pr in g['meshes'][0]['primitives']:
  a=pr['attributes'];ix=get(a['JOINTS_0'])[:,0].astype(int);v=get(a['POSITION'])-rw[ix];verts.append(v);ids.append(ix);mat=g['materials'][pr['material']]['name'];
  if mat in ['eye','white','ink']:
   front.extend(v[(ix==5)&(v[:,2]>.10)])
 return np.concatenate(verts),np.concatenate(ids),np.array(front)
models=[(base,*skinparts(base))]+[(D/p['path'],*skinparts(D/p['path'])) for p in vm['source_models']]
for rec in vm['assets']:
 p=O/rec['path'];ck(p.name+' hash',sha(p)==rec['sha256']);sc=tm.load(p,force='scene',process=False);ck(p.name+' names',set(sc.graph.nodes_geometry)==set(rec['nodes']));ck(p.name+' bounds',np.max(abs(sc.bounds-np.array(rec['bounds_m'])))<1e-6);ck(p.name+' geometry',all(len(m.faces)>0 and np.isfinite(m.vertices).all() and min(m.area_faces)>1e-13 for m in sc.geometry.values()));ck(p.name+' attachment',rec['joint'] in names and rec['translation_m']==[0,0,0]);
 if rec.get('expression_id'):
  T,k=sc.graph.get('face_cover');m=sc.geometry[k];tri=tm.transform_points(m.vertices,T)[m.faces];a=tri[:,0,:2];d=tri[:,1,:2]-a;e=tri[:,2,:2]-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0];good=abs(det)>1e-12;a,d,e,det,tri=a[good],d[good],e[good],det[good],tri[good]
  gaps=[]
  for mod,v,ix,front in models[1:]:
   for pt in front:
    w=pt[:2]-a;u=(w[:,0]*e[:,1]-w[:,1]*e[:,0])/det;v0=(d[:,0]*w[:,1]-d[:,1]*w[:,0])/det;ok=(u>=-1e-7)&(v0>=-1e-7)&(u+v0<=1+1e-7)
    if ok.any():z=tri[:,0,2]+u*(tri[:,1,2]-tri[:,0,2])+v0*(tri[:,2,2]-tri[:,0,2]);gaps.append(float(z[ok].max()-pt[2]))
    else:gaps.append(-1)
  ck(p.name+' prototype old features occluded',min(gaps)>-.001,{'minimum_cover_margin_m':min(gaps)})
for c in pack['clips']:
 id=c['id'];f=c['frames'];d=c['duration_s'];times=np.array([x['t'] for x in f]);q=np.array([x['q'] for x in f]);p=np.array([x['p'] for x in f]);m=c['markers_s'];ck(id+' duration',times[0]==0 and abs(times[-1]-d)<1e-8 and np.all(np.diff(times)>0));ck(id+' unit quaternions',np.max(abs(np.linalg.norm(q,axis=2)-1))<2e-6 and q.shape[1:]==(18,4));ck(id+' identity root',np.allclose(abs(q[:,0,3]),1,atol=1e-6) and np.max(abs(q[:,0,:3]))<1e-6);ck(id+' markers exact',all(np.min(abs(times-t))<1e-6 for t in m.values()));
 ts=np.array(sorted(set([round(t,6) for t in np.arange(0,d,1/120)]+list(times))));M=np.stack([Slerp(times,R.from_quat(q[:,i]))(ts).as_matrix() for i in range(18)],axis=1);pos=np.zeros((len(ts),18,3));G=np.zeros_like(M)
 for i,pa in enumerate(parents):
  tr=np.array([np.interp(ts,times,p[:,j]) for j in range(3)]).T if i==1 else np.tile(rest[i],(len(ts),1));pos[:,i]=tr if pa<0 else pos[:,pa]+np.einsum('nij,nj->ni',G[:,pa],tr);G[:,i]=M[:,i] if pa<0 else G[:,pa]@M[:,i]
 lengths=np.array([np.linalg.norm(pos[:,i]-pos[:,pa],axis=1) for i,pa in enumerate(parents) if pa>=0 and i!=1]);ref=np.array([np.linalg.norm(rest[i]) for i,pa in enumerate(parents) if pa>=0 and i!=1]);ck(id+' preserved limbs',np.max(abs(lengths-ref[:,None]))<1e-6)
 root=np.array(c['suggested_root_path']['samples']);rootv=np.stack([np.interp(ts,root[:,0],root[:,i]) for i in (1,2,3)],axis=1);plant=0
 for j,intervals in c['support_foot_intervals_s'].items():
  for a,b in intervals:
   mask=(ts>=a-1e-8)&(ts<=b+1e-8);coords=pos[mask,I[j]]+rootv[mask];plant=max(plant,float(np.max(np.linalg.norm(coords-coords[0],axis=1))))
 floor={}
 for mp,v,ix,_ in models:
  # y only, vectorized in small slices to avoid large allocations
  lowest=10
  for i in range(0,len(ts),24):
   ys=np.einsum('tnj,nj->tn',G[i:i+24,ix,1,:],v)+pos[i:i+24,ix,1];lowest=min(lowest,float(ys.min()))
  floor[mp.stem]=lowest
 ck(id+' support ankle drift <=35mm',plant<=.035,plant);ck(id+' floor tolerance source/prototypes',min(floor.values())>=-.020,floor)
 maxangle=float(np.max(np.degrees(2*np.arccos(np.clip(abs(np.sum(q[:-1]*q[1:],axis=2)),0,1)))))
 ck(id+' adjacent rotation bounded',maxangle<70,maxangle)
 if c['loop']:ck(id+' loop seam',np.max(abs(p[0]-p[-1]))<1e-6 and np.min(abs(np.sum(q[0]*q[-1],axis=1)))>.999999)
 if 'contact_start' in m:
  ck(id+' ordered phase',0<=m['contact_start']<=m['contact_peak']<=m['contact_end']<=m['recovery_start']<=m['chain_open']<=m['ready']==d);mask=(ts>=m['contact_start'])&(ts<=m['contact_end']);ck(id+' planted active root fixed',np.max(np.linalg.norm(rootv[mask]-rootv[mask][0],axis=1))<1e-6)
 if 'contact_trajectory' in c:
  tr=c['contact_trajectory'];ii=I[tr['joint']];off=np.array(tr['contact_offset_joint_local_m']);indices=np.searchsorted(ts,times);tip=pos[indices,ii]+np.einsum('nij,j->ni',G[indices,ii],off);err=np.max(abs(tip-np.array(tr['samples'])[:,4:7]));ck(id+' contact FK parity',err<5e-6,err)
 metrics[id]={'frames':len(f),'support_ankle_drift_m':plant,'minimum_skin_y_m':floor,'max_key_rotation_deg':maxangle}
 ck(id+' action binding',any(x['clip']==id for x in am['action_bindings'][c['art_intent']['action_key']]))
fx=json.loads((O/'assets/art/effects/ART-010/impact_presets.json').read_text());ck('six FX presets',len(fx['presets'])==6 and fx['no_fullscreen_flash']);ck('FX duration & opacity bounds',all(0<p['duration_s']<1 and all(0<=y<=1 for l in p['layers'] for _,y in l['opacity_keys']) for p in fx['presets'].values()))
fail=[c for c in checks if not c['pass']];report={'scope':'offline independent reimport and interpolation, no engine tests','passed':len(checks)-len(fail),'total':len(checks),'failures':fail,'checks':checks,'metrics':metrics};(E/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(report['passed'],report['total']);print(json.dumps(fail,indent=1));print('max support',max(x['support_ankle_drift_m'] for x in metrics.values()));assert not fail
