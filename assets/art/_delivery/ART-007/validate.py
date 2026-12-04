"""ART-007 independent offline validation. python validate.py ART002_REPO ART001_005_REPO ART006_REPO OUTPUT_REPO."""
import sys,json,hashlib,struct,math
from pathlib import Path
import numpy as np,trimesh
from scipy.spatial.transform import Rotation,Slerp
D2,D,D6,O=map(Path,sys.argv[1:5]);A=O/'assets/art';E=A/'_delivery/ART-007';C={};report={};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(n,v):C[n]=bool(v)
def glb(p):
 b=p.read_bytes();magic,version,total=struct.unpack_from('<III',b);n,t=struct.unpack_from('<II',b,12);j=json.loads(b[20:20+n]);bn,bt=struct.unpack_from('<II',b,20+n);assert (magic,version,total,t,bt)==(0x46546c67,2,len(b),0x4e4f534a,0x004e4942);return j,b[28+n:28+n+bn]
def read(j,b,k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
def scenecheck(p):
 j,b=glb(p);s=trimesh.load(p,force='scene',process=False);pr=p.stem+':';ck(pr+'import',len(s.graph.nodes_geometry)>0);ck(pr+'finite_nonzero_geometry',all(np.isfinite(m.vertices).all() and len(m.faces)>0 and np.min(m.area_faces)>1e-12 for m in s.geometry.values()));ck(pr+'embedded_materials',all('uri' not in x for x in j['buffers']) and not j.get('images') and all(x.get('name') for x in j['materials']));return s
vm=json.loads((A/'vehicles/damage/ART-007/sedan_damage_map.json').read_text());source=D2/vm['source']['path'];ck('sedan_exact',sha(source)==vm['source']['sha256']=='043151a08fb339fed528e4817e884f03172ec411d5e9887ef02ab51095cd58a0');s=trimesh.load(source,force='scene',process=False);meta=json.loads(source.with_suffix('.delivery.json').read_text());ck('all_original_pivots_preserved',vm['preserved_source_pivots']==meta['node_transforms']);hidden=vm['base_adapter']['hide_source_nodes']+sum([v['hide_source_nodes'] for v in vm['regions'].values()],[]);ck('disjoint_mesh_only_swap',len(hidden)==len(set(hidden)) and set(hidden)<=set(s.graph.nodes_geometry) and not set(meta['node_transforms'])&set(hidden));vreport={};node_data={}
for region,stage,rec in [('center','0',vm['base_adapter'])]+[(r,k,x) for r,v in vm['regions'].items() for k,x in v['stages'].items()]:
 p=O/rec['path'];sc=scenecheck(p);pr=f'{region}_{stage}:';ck(pr+'hash',sha(p)==rec['sha256']);ck(pr+'nodes',set(sc.graph.nodes_geometry)=={x['node'] for x in rec['nodes']});ck(pr+'bounds',np.allclose(sc.bounds,rec['bounds_m'],atol=2e-6));ck(pr+'triangle_count',sum(len(sc.geometry[sc.graph.get(n)[1]].faces) for n in sc.graph.nodes_geometry)==rec['triangles']);
 for x in rec['nodes']:
  n=x['node'];T,g=sc.graph.get(n);m=sc.geometry[g];pr2=pr+n+':';parent=x['attach_parent'];sourceparent=s.graph.get(parent)[0];ck(pr2+'attachment',np.allclose(T,x['rest_vehicle_matrix_row_major'],atol=1e-7) and np.allclose(sourceparent@np.array(x['rest_node_local_matrix_row_major']),T,atol=1e-7));ck(pr2+'local_bounds',np.allclose(m.bounds,x['local_bounds_m'],atol=2e-6));
  if x['source_node']:
   ck(pr2+'source_pivot',np.allclose(T,s.graph.get(x['source_node'])[0],atol=1e-7))
  if x['detachable']:
   box=x['detached_proxy'];bc=np.array(box['center_m']);bs=np.array(box['size_m']);ck(pr2+'proxy_contains_mesh',np.all(bs>0) and np.all(m.bounds[0]>=bc-bs/2-2e-6) and np.all(m.bounds[1]<=bc+bs/2+2e-6));
  node_data[(region,stage,n)]=(T,m)
 vreport[region+'_'+stage]={'triangles':rec['triangles'],'bounds_m':rec['bounds_m'],'detachable':[x['node'] for x in rec['nodes'] if x['detachable']]}
# Distinct staged silhouette, unchanged pivots, independent sides. Compare actual mesh geometry in vehicle coordinates.
for region,sign,deck in [('front',1,'front_hood'),('rear',-1,'rear_trunk_lid')]:
 vals=[]
 for stage in '012':
  T,m=node_data[(region,stage,deck)];v=trimesh.transform_points(m.vertices,T);vals.append({'end_z_m':float((sign*v[:,2]).max()),'peak_y_m':float(v[:,1].max())})
 ck(region+':monotonic_crumple',vals[0]['end_z_m']>vals[1]['end_z_m']>vals[2]['end_z_m'] and vals[0]['peak_y_m']<vals[1]['peak_y_m']<vals[2]['peak_y_m']);ck(region+':large_silhouette_delta',vals[0]['end_z_m']-vals[2]['end_z_m']>.30 and vals[2]['peak_y_m']-vals[0]['peak_y_m']>.12);vreport[region+'_measured']=vals
for region,sign in [('side_L',1),('side_R',-1)]:
 vals=[]
 for stage in '012':
  n='door_front_'+region[-1]+'_pivot_skin';T,m=node_data[(region,stage,n)];v=trimesh.transform_points(m.vertices,T);vals.append(float((sign*v[:,0]).min()))
 ck(region+':monotonic_inward_dent',vals[0]>vals[1]>vals[2] and vals[0]-vals[2]>.12);vreport[region+'_measured_min_outward_x_m']=vals
report['vehicle']=vreport
# Read exact rigid skin, reconstruct animation poses independently, compare contact samples.
pack=json.loads((A/'characters/motion/ART-007_motion.json').read_text());oldp=D/'assets/art/characters/motion/ART-005_motion.json';old6p=D6/'assets/art/characters/motion/ART-006_motion.json';old=json.loads(oldp.read_text());old6=json.loads(old6p.read_text());r=pack['source_rig'];names=r['joint_names'];parents=r['parents'];rest=np.array(r['rest_local_translation_m']);base=D/r['path'];j,b=glb(base);ck('exact_rig',sha(base)==r['sha256']=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31');ck('exact_motion_dependencies',sha(oldp)==pack['source_motion_sha256'] and sha(old6p)==pack['source_art006_sha256']);ck('rig_metadata_and_hierarchy',r==old['source_rig'] and [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]==names and all(i in j['nodes'][p].get('children',[]) for i,p in enumerate(parents) if p>=0));ck('no_clip_overwrite',not {x['id'] for x in pack['clips']}&{x['id'] for x in old['clips']+old6['clips']});ck('seventeen_unique_clips',len({x['id'] for x in pack['clips']})==17)
rw=rest.copy()
for i,p in enumerate(parents):
 if p>=0:rw[i]+=rw[p]
vs=[];ixs=[];tri={x:[] for x in names}
for p in j['meshes'][0]['primitives']:
 a=p['attributes'];ix=read(j,b,a['JOINTS_0'])[:,0].astype(int);v=read(j,b,a['POSITION']).astype(float)-rw[ix];f=read(j,b,p['indices']).reshape(-1,3);vs.append(v);ixs.append(ix)
 for i,name in enumerate(names):tri[name].extend(v[f[(ix[f]==i).all(1)]])
V=np.concatenate(vs);IX=np.concatenate(ixs);tri={k:np.array(x) for k,x in tri.items()};guard=old['clips'][0]['frames'][0];mir=next(c for c in pack['clips'] if c['id']=='ready_guard_mirrored')['frames'][0];mreport={}
for c in pack['clips']:
 name=c['id'];pr=name+':';fr=c['frames'];t=np.array([x['t'] for x in fr]);p=np.array([x['p'] for x in fr]);q=np.array([x['q'] for x in fr]);d=c['duration_s'];m=c['markers_s'];ck(pr+'ordered_times_markers',t[0]==0 and abs(t[-1]-d)<1e-8 and np.all(np.diff(t)>0) and all(np.min(abs(t-z))<1e-7 for z in m.values()));ck(pr+'quaternion_normalization',np.max(abs(np.linalg.norm(q,axis=2)-1))<2e-6 and np.isfinite(q).all() and np.isfinite(p).all());ck(pr+'fixed_root',np.allclose(abs(q[:,0,3]),1,atol=1e-6) and np.max(abs(q[:,0,:3]))<1e-6)
 end=mir if c['art_intent'].get('requires_mirrored_guard') else guard;ck(pr+'guard_endpoints',all(np.max(abs(p[k]-end['p']))<1e-6 and np.min(abs(np.sum(q[k]*end['q'],axis=1)))>1-1e-6 for k in [0,-1]));ts=np.unique(np.r_[np.arange(0,d,1/120),t]);ts=ts[ts<=d];Q=np.stack([Slerp(t,Rotation.from_quat(q[:,i]))(ts).as_matrix() for i in range(18)],axis=1);PEL=np.stack([np.interp(ts,t,p[:,i]) for i in range(3)],axis=-1);n=len(ts);xyz=np.zeros((n,18,3));mat=np.zeros((n,18,3,3));err=0
 for i,pa in enumerate(parents):
  trans=PEL if i==1 else np.broadcast_to(rest[i],(n,3));xyz[:,i]=trans if pa<0 else xyz[:,pa]+np.einsum('nij,nj->ni',mat[:,pa],trans);mat[:,i]=Q[:,i] if pa<0 else mat[:,pa]@Q[:,i]
  if i>1:err=max(err,float(np.max(abs(np.linalg.norm(xyz[:,i]-xyz[:,pa],axis=1)-np.linalg.norm(rest[i])))))
 low=np.full(n,100.);high=np.full(n,-100.);soles={}
 for i in range(18):
  v=V[IX==i]
  if not len(v):continue
  posed=np.einsum('nij,kj->nki',mat[:,i],v)+xyz[:,i,None,:];low=np.minimum(low,posed[:,:,1].min(1));high=np.maximum(high,posed[:,:,1].max(1));
  if i in [14,17]:soles[i]=posed[:,:,1].min(1)
 ang=float(np.max(np.degrees(2*np.arccos(np.clip(abs(np.sum(q[1:]*q[:-1],axis=2)),0,1)))));ck(pr+'no_stretch',err<1e-6);ck(pr+'floor_clearance',low.min()>-.025);ck(pr+'height_bound',high.max()<2.15);ck(pr+'rotation_continuity',ang<75);rec={'samples':len(ts),'keyframes':len(t),'minimum_skin_y_m':float(low.min()),'max_bone_length_error_m':err,'max_local_key_step_deg':ang}
 if 'contact_trajectory' in c:
  x=c['contact_trajectory'];i=names.index(x['joint']);tip=xyz[:,i]+np.einsum('nij,j->ni',mat[:,i],np.array(x['contact_offset_joint_local_m']));values=np.array(x['samples']);idx=[np.argmin(abs(ts-t0)) for t0 in values[:,0]];e=max(float(np.max(abs(values[:,1:4]-xyz[idx,i]))),float(np.max(abs(values[:,4:]-tip[idx]))));ck(pr+'contact_fk_parity',e<2e-5);ck(pr+'contact_order',0<m['windup_end']<m['contact_start']<m['contact_peak']<m['contact_end']<=m['follow_through']<d);peak=np.argmin(abs(ts-m['contact_peak']));rec['contact_peak_m']=tip[peak].tolist();rec['contact_error_m']=e
  if name.startswith('punch'):ck(pr+'positive_forward_contact',tip[peak,2]>.5);ck(pr+'correct_contact_hand',x['joint']=='hand_'+name.split('_')[1]);ck(pr+'intent_height',tip[peak,1]>1.30 if name.endswith('head') else tip[peak,1]<1.05)
 if 'suggested_root_path' in c:
  a=np.array(c['suggested_root_path']['samples']);target={'sidestep_L':[.48,0,0],'sidestep_R':[-.48,0,0],'evade_back':[0,0,-.42]}[name];ck(pr+'correct_path_side',np.allclose(a[0,1:],0) and np.allclose(a[-1,1:],target));root=np.stack([np.interp(ts,a[:,0],a[:,i]) for i in [1,2,3]],axis=1);foot_world=xyz[:,[14,17]]+root[:,None,:];lead=0 if name=='sidestep_L' else 1;drifts=[]
  for k,(aa,bb) in [(lead,(0,.07)),(lead,(.29,d)),(1-lead,(0,.32)),(1-lead,(.56,d))]:
   mask=(ts>=aa)&(ts<=bb);drifts.append(float(np.max(np.linalg.norm(foot_world[mask,k]-foot_world[mask,k][0],axis=1))))
  ck(pr+'virtual_root_plant',max(drifts)<.025);rec['virtual_world_plant_drift_m']=max(drifts);rec['reference_root_end_m']=target
 mreport[name]=rec
report['motion']=mreport
# Injury attachment fits to exact rigid skin, positive gap and visible width. No simulated injury rules.
inj=json.loads((A/'characters/injury/ART-007/ART-007_injury_map.json').read_text());ck('region_IDs_unchanged',set(inj['regions'])=={'head','torso','arm_L','arm_R','leg_L','leg_R'});ck('injury_levels_0_3',set(inj['level_visibility'])=={'0','1','2','3'});ck('injury_source',inj['source_ART006_map_sha256']==sha(D6/'assets/art/characters/injury/ART-006_injury_map.json'));ireport={}
# True closest triangle distances (sample all vertices, chunked); base surface and positive radial offset.
for region,entry in inj['regions'].items():
 p=O/entry['asset'];sc=scenecheck(p);ck(region+':mark_hash_nodes',sha(p)==entry['sha256'] and set(sc.graph.nodes_geometry)==set(entry['nodes_low_to_high']) and entry['joint'] in names); vv=np.concatenate([trimesh.transform_points(sc.geometry[sc.graph.get(n)[1]].vertices,sc.graph.get(n)[0]) for n in sc.graph.nodes_geometry]); t=tri[entry['joint']];m=trimesh.Trimesh(vertices=t.reshape(-1,3),faces=np.arange(t.size//3).reshape(-1,3),process=False);dist=[]
 for start in range(0,len(vv),64):dist.extend(trimesh.proximity.closest_point_naive(m,vv[start:start+64])[1])
 ck(region+':surface_fit',max(dist)<.018 and np.isfinite(dist).all());ireport[region]={'max_surface_distance_m':float(max(dist)),'bounds_m':sc.bounds.tolist(),'triangles':sum(len(x.faces) for x in sc.geometry.values())}
# Expression fit: compare actual face-cover triangle depths using projected xy barycentric tests.
def frontz(tr,xy):
 a=tr[:,0,:2];d=tr[:,1,:2]-a;e=tr[:,2,:2]-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0];ok=abs(det)>1e-12;a=a[ok];d=d[ok];e=e[ok];det=det[ok];tr=tr[ok];w=xy-a;u=(w[:,0]*e[:,1]-w[:,1]*e[:,0])/det;v=(d[:,0]*w[:,1]-d[:,1]*w[:,0])/det;mask=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8);z=tr[:,0,2]+u*(tr[:,1,2]-tr[:,0,2])+v*(tr[:,2,2]-tr[:,0,2]);return float(z[mask].max()) if mask.any() else -1
entry=inj['regions']['head'];p=O/entry['expression_cover_asset'];sc=scenecheck(p);ck('head_expression_hash',sha(p)==entry['expression_cover_sha256']);vv=np.concatenate([np.r_[m.vertices,m.triangles_center] for m in sc.geometry.values()]);head=tri['head']
for f in sorted((D/'assets/art/characters/expressions').glob('*.glb')):
 sr=trimesh.load(f,force='scene',process=False);T,g=sr.graph.get('face_cover');m=sr.geometry[g];tt=np.concatenate([head,trimesh.transform_points(m.vertices,T)[m.faces]]);gap=np.array([v[2]-frontz(tt,v[:2]) for v in vv]);ck('face_'+f.stem+':visible_fit',gap.min()>-.002 and gap.max()<.045);ireport['face_'+f.stem]={'min_gap_m':float(gap.min()),'max_gap_m':float(gap.max())}
report['injury']=ireport
p=A/'characters/equipment/ART-007/puff_paddle.glb';sc=scenecheck(p);tool=json.loads(p.with_suffix('.delivery.json').read_text());ck('puff_existing_ID_hand_fit',tool['catalog_id']=='gp.tool.puff' and tool['visual_ref']=='toybox.puff' and tool['attachment']['joint']=='hand_R' and sha(p)==tool['sha256']);ck('puff_tip_bounds',np.all(np.array(tool['sweep_reference']['tip_joint_local_m'])>=sc.bounds[0]-1e-6) and np.all(np.array(tool['sweep_reference']['tip_joint_local_m'])<=sc.bounds[1]+1e-6));report['puff_paddle']={'bounds_m':sc.bounds.tolist(),'triangles':sum(len(m.faces) for m in sc.geometry.values())}
report={'scope':'Independent offline GLB reimport, source-hash and local-transform checks, measured staged mesh bounds, 120 Hz rigid skin FK, actual surface distances, contact marker and virtual-root-path checks. No Godot gameplay or creative acceptance.','passed':sum(C.values()),'total':len(C),'failed':[k for k,v in C.items() if not v],'checks':C,**report};(E/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('passed',report['passed'],'/',report['total'],'failed',report['failed']);print('vehicle metrics:',{k:v for k,v in vreport.items() if 'measured' in k});sys.exit(0 if all(C.values()) else 1)
