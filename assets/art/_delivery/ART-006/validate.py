"""Independent ART-006 verification. python validate.py <dependency root> <output root>.
No Godot, gameplay, collision or creative acceptance claimed.
"""
import sys,pathlib,json,struct,hashlib,math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
import trimesh
D=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]); E=O/'assets/art/_delivery/ART-006'; A=O/'assets/art'; pack=json.loads((A/'characters/motion/ART-006_motion.json').read_text()); base=D/'assets/art/characters/stickman_base.glb'; oldpath=D/'assets/art/characters/motion/ART-005_motion.json'; old=json.loads(oldpath.read_text()); r=pack['source_rig']; names=r['joint_names']; rest=np.array(r['rest_local_translation_m']); parents=r['parents']; C={}; reports={}
def ck(n,v): C[n]=bool(v)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def glb(p):
 b=p.read_bytes();magic,version,total=struct.unpack_from('<III',b);n,t=struct.unpack_from('<II',b,12); j=json.loads(b[20:20+n]);bn,bt=struct.unpack_from('<II',b,20+n);assert (magic,version,total,t,bt)==(0x46546c67,2,len(b),0x4e4f534a,0x004e4942);return j,b[28+n:28+n+bn]
def read(j,b,k):
 a=j['accessors'][k]; v=j['bufferViews'][a['bufferView']]; dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
s,b=glb(base); ck('base_exact_sha',sha(base)==r['sha256']=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31');ck('ART005_exact_sha',sha(oldpath)==pack['source_motion_sha256']);ck('same_source_metadata',r==old['source_rig']);ck('18_exact_names',[s['nodes'][i]['name'] for i in s['skins'][0]['joints']]==names and len(names)==18);ck('rest_matches',np.allclose(rest,[s['nodes'][i]['translation'] for i in range(18)]));ck('parent_graph',all(i in s['nodes'][p].get('children',[]) for i,p in enumerate(parents) if p>=0));ck('no_old_clip_overwrite',not ({c['id'] for c in old['clips']} & {c['id'] for c in pack['clips']}));ck('five_distinct_clips',len({c['id'] for c in pack['clips']})==5)
rest_world=rest.copy()
for i,p in enumerate(parents):
 if p>=0:rest_world[i]+=rest_world[p]
parts=[]
for pr in s['meshes'][0]['primitives']:
 a=pr['attributes'];ix=read(s,b,a['JOINTS_0'])[:,0].astype(int);parts.append((read(s,b,a['POSITION']).astype(float)-rest_world[ix],ix));ck('source_single_joint_weights_'+str(pr['material']),np.allclose(read(s,b,a['WEIGHTS_0'])[:,0],1))
V=np.concatenate([v for v,i in parts]);IX=np.concatenate([i for v,i in parts]); ready=next(c for c in old['clips'] if c['id']=='ready_guard')['frames'][0];P0=np.array(ready['p']);Q0=np.array(ready['q'])
for c in pack['clips']:
 name=c['id'];pre=name+':';fr=c['frames'];t=np.array([f['t'] for f in fr]);q=np.array([f['q'] for f in fr]);p=np.array([f['p'] for f in fr]);dur=c['duration_s'];m=c['markers_s'];ck(pre+'array_shapes',q.shape==(len(t),18,4) and p.shape==(len(t),3));ck(pre+'time_monotonic',t[0]==0 and t[-1]==dur and np.all(np.diff(t)>0));ck(pre+'finite',np.isfinite(q).all() and np.isfinite(p).all());ck(pre+'unit_quaternions',np.max(abs(np.linalg.norm(q,axis=2)-1))<1e-6);ck(pre+'sign_continuity',np.min(np.sum(q[1:]*q[:-1],axis=2))>=-1e-6);ck(pre+'root_fixed',np.allclose(q[:,0],[0,0,0,1]));ck(pre+'markers_exact',all(np.min(abs(t-v))<1e-7 and 0<=v<=dur for v in m.values()));ck(pre+'loop_or_ready_end',np.max(abs(p[-1]-(p[0] if c['loop'] else P0)))<1e-6 and np.min(abs(np.sum(q[-1]*(q[0] if c['loop'] else Q0),axis=1)))>1-1e-6)
 if not c['loop']:ck(pre+'ready_start',np.max(abs(p[0]-P0))<1e-6 and np.min(abs(np.sum(q[0]*Q0,axis=1)))>1-1e-6)
 ts=np.unique(np.r_[np.arange(0,dur,1/120),t]);ts=ts[ts<=dur]; Q=np.stack([Slerp(t,Rotation.from_quat(q[:,i]))(ts).as_matrix() for i in range(18)],axis=1); PEL=np.stack([np.interp(ts,t,p[:,i]) for i in range(3)],axis=-1); n=len(ts);xyz=np.zeros((n,18,3)); mat=np.zeros((n,18,3,3));err=0
 for i,pa in enumerate(parents):
  trans=PEL if i==1 else np.broadcast_to(rest[i],(n,3));xyz[:,i]=trans if pa<0 else xyz[:,pa]+np.einsum('nij,nj->ni',mat[:,pa],trans);mat[:,i]=Q[:,i] if pa<0 else mat[:,pa]@Q[:,i]
  if i>1:err=max(err,float(np.max(abs(np.linalg.norm(xyz[:,i]-xyz[:,pa],axis=1)-np.linalg.norm(rest[i])))))
 low=np.full(n,100.); high=np.full(n,-100.);soles={}
 for i in range(18):
  v=V[IX==i];posed=np.einsum('nij,kj->nki',mat[:,i],v)+xyz[:,i,None,:] if len(v) else None
  if posed is None:continue
  low=np.minimum(low,posed[:,:,1].min(1));high=np.maximum(high,posed[:,:,1].max(1));
  if i in (14,17):soles[i]=posed[:,:,1].min(1)
 ang=float(np.max(np.degrees(2*np.arccos(np.clip(abs(np.sum(q[1:]*q[:-1],axis=2)),0,1)))));ck(pre+'no_stretch',err<1e-6);ck(pre+'floor_clearance',low.min()>-.025);ck(pre+'height_bound',high.max()<2.15);ck(pre+'rotation_continuity',ang<75)
 report={'frames':len(t),'interpolated_sample_count':n,'min_skin_y_m':float(low.min()),'max_skin_y_m':float(high.max()),'max_bone_length_error_m':err,'max_local_key_step_deg':ang}
 if c['loop']:
  d=c['locomotion'];e=[];dz=[];lift={}
  for i in (14,17):
   namejoint=names[i];role='injured' if namejoint[-1]==d['injured_side'] else 'healthy';sfrac=d['stance_fraction_by_role'][role];ph=(ts/dur+d['foot_phase_offsets_cycles'][namejoint])%1; mask=ph<sfrac-1e-7;e.append(float(np.max(abs(soles[i][mask]))));z=d['reference_speed_mps']*dur*(sfrac/2-ph[mask]);dz.append(float(np.max(abs(xyz[mask,i,2]-z))));lift[role]=float(soles[i].max())
  ck(pre+'planted_sole',max(e)<.025);ck(pre+'reference_stride_drift',max(dz)<.025);ck(pre+'injured_clearance_asymmetry',lift['injured']<lift['healthy']*.6);ck(pre+'healthy_stance_longer',d['stance_fraction_by_role']['healthy']>d['stance_fraction_by_role']['injured']);report.update(max_plant_error_m=max(e),max_reference_plant_z_error_m=max(dz),max_sole_lift_m=lift)
 else:
  j=names.index(c['contact_trajectory']['joint']);offset=np.array(c['contact_trajectory']['contact_offset_joint_local_m']);tip=xyz[:,j]+np.einsum('nij,j->ni',mat[:,j],offset);ti=np.array(c['contact_trajectory']['samples']);idx=[np.where(abs(ts-x)<1e-9)[0][0] for x in ti[:,0]]; e=max(np.max(abs(ti[:,1:4]-xyz[idx,j])),np.max(abs(ti[:,4:]-tip[idx])));ck(pre+'contact_fk_matches',e<2e-5);ck(pre+'contact_order',0<m['windup_end']<m['contact_start']<m['contact_peak']<m['contact_end']<=m['follow_through']<dur);win=(ts>=m['contact_start'])&(ts<=m['contact_end']);peak=int(np.argmin(abs(ts-m['contact_peak'])));ck(pre+'forward_contact',tip[win,2].min()>.3);ck(pre+'contact_point_above_floor',tip[win,1].min()>-.025);ck(pre+'distinct_contact_height',tip[peak,1]>.50 if name=='standing_kick' else tip[peak,1]<.22);planted=(14,) if 'kick' in name else (14,17);drift=max(float(np.max(np.linalg.norm(xyz[:,i]-xyz[0,i],axis=1))) for i in planted);ck(pre+'support_ankle_drift',drift<.025);report.update(contact_fk_error_m=float(e),contact_peak_xyz_m=tip[peak].tolist(),contact_window_min_xyz_m=tip[win].min(0).tolist(),contact_window_max_xyz_m=tip[win].max(0).tolist(),max_support_ankle_drift_m=drift)
 reports[c['id']]=report
inj=json.loads((A/'characters/injury/ART-006_injury_map.json').read_text()); fx=json.loads((A/'effects/ART-006/impact_presets.json').read_text()); expected={'head','torso','arm_L','arm_R','leg_L','leg_R'}; ck('six_agreed_regions',set(inj['regions'])==expected);ck('four_visual_levels',set(inj['level_visibility'])=={'0','1','2','3'});ck('injury_source_rig',inj['source_rig_sha256']==r['sha256']);ck('limp_side_mapping',inj['limp_clip_by_confirmed_side']=={'L':'limp_L','R':'limp_R'}); asset_reports={}
for f in sorted((A/'characters/injury').glob('*.glb')):
 j,b2=glb(f);scene=trimesh.load(f,force='scene');v=np.concatenate([m.vertices for m in scene.geometry.values()]);pr=f.stem+':';ck(pr+'geometry_reimport',len(scene.geometry)==2 and np.isfinite(v).all());ck(pr+'valid_triangles',all(m.area_faces.min()>1e-12 for m in scene.geometry.values()));ck(pr+'no_external_resources',all('uri' not in x for x in j['buffers']) and not j.get('images'));ck(pr+'material_ids',all(m.get('name') for m in j['materials']));ck(pr+'small_attachment_bounds',np.max(abs(v))<.26);asset_reports[f.stem]={'bounds_m':scene.bounds.tolist(),'triangles':int(sum(len(m.faces) for m in scene.geometry.values())),'nodes':list(scene.graph.nodes_geometry)}
for region,a in inj['regions'].items():
 ck(region+':joint_exists',a['joint'] in names); sc=trimesh.load(O/a['asset'],force='scene');ck(region+':nodes_exist',set(a['nodes_low_to_high'])==set(sc.graph.nodes_geometry));ck(region+':valid_transform',np.isfinite(a['translation_m']).all() and np.isclose(np.linalg.norm(a['rotation_xyzw']),1) and min(a['scale'])>0)
# Check face overlay visibility versus actual authored covers, using 2D triangle barycentric test at each vertex and triangle centroid.
def frontz(tri,xy):
 a=tri[:,0,:2];d=tri[:,1,:2]-a;e=tri[:,2,:2]-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0];ok=abs(det)>1e-12;a=a[ok];d=d[ok];e=e[ok];det=det[ok];tri=tri[ok];v=xy-a;u=(v[:,0]*e[:,1]-v[:,1]*e[:,0])/det;w=(d[:,0]*v[:,1]-d[:,1]*v[:,0])/det;mask=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7);z=tri[:,0,2]+u*(tri[:,1,2]-tri[:,0,2])+w*(tri[:,2,2]-tri[:,0,2]);return float(z[mask].max()) if mask.any() else -1
base_tri=[]
for pr in s['meshes'][0]['primitives']:
 a=pr['attributes'];ix=read(s,b,a['JOINTS_0'])[:,0].astype(int);vv=read(s,b,a['POSITION']).astype(float)-rest_world[ix];ii=read(s,b,pr['indices']).reshape(-1,3);base_tri.append(vv[ii[(ix[ii]==5).all(1)]])
base_tri=np.concatenate(base_tri)
for variant in ['base','neutral','happy','angry','surprised','worried','dazed']:
 patch=trimesh.load(A/'characters/injury'/('face_marks.glb' if variant=='base' else 'face_marks_expression.glb'),force='scene');tri=base_tri.copy()
 if variant!='base':
  sc=trimesh.load(D/'assets/art/characters/expressions'/(variant+'.glb'),force='scene');T,gg=sc.graph.get('face_cover');me=sc.geometry[gg];tri=np.concatenate([tri,trimesh.transform_points(me.vertices,T)[me.faces]])
 points=np.concatenate([np.concatenate([m.vertices,m.triangles_center]) for m in patch.geometry.values()]);gap=np.array([v[2]-frontz(tri,v[:2]) for v in points]);ck('face_'+variant+':surface_clearance',gap.min()>-.0015 and gap.max()<.035);asset_reports['face_'+variant]={'min_surface_gap_m':float(gap.min()),'max_surface_gap_m':float(gap.max())}
# Validate body mark placement against actual source bone-local mesh surface.
for region,a in inj['regions'].items():
 if region=='head':continue
 i=names.index(a['joint']); tris=[]
 for pr in s['meshes'][0]['primitives']:
  at=pr['attributes'];ix=read(s,b,at['JOINTS_0'])[:,0].astype(int);vv=read(s,b,at['POSITION']).astype(float)-rest_world[ix];ii=read(s,b,pr['indices']).reshape(-1,3);tris.append(vv[ii[(ix[ii]==i).all(1)]])
 tri=np.concatenate(tris);sc=trimesh.load(O/a['asset'],force='scene');points=np.concatenate([np.concatenate([m.vertices,m.triangles_center]) for m in sc.geometry.values()]);points=Rotation.from_quat(a['rotation_xyzw']).apply(points*np.array(a['scale']))+np.array(a['translation_m']);gap=np.array([v[2]-frontz(tri,v[:2]) for v in points]);ck(region+':surface_fit',gap.min()>-.0015 and gap.max()<.015);asset_reports[region]={'min_surface_gap_m':float(gap.min()),'max_surface_gap_m':float(gap.max())}
for x in inj['gear_detachment']:ck('gear:'+x['slot']+':source_hash',sha(D/x['asset'])==x['sha256']);ck('gear:'+x['slot']+':joint_exists',x['attachment']['joint'] in names)
keys={'hit','critical','effective','resisted','immune','stagger_resisted','bleed','gear_detached'};ck('eight_agreed_effects',set(fx['presets'])==keys);ck('bleed_off_by_default',fx['settings_defaults']['stylized_blood']==False and fx['presets']['bleed']['requires_visual_setting']=='stylized_blood');ck('critical_lightning',any(l['shape']=='lightning_polylines' for l in fx['presets']['critical']['layers']));ck('immune_distinct_glyph',fx['presets']['immune']['layers'][0]['shape']!=fx['presets']['resisted']['layers'][0]['shape']);ck('reduced_flash_default',fx['settings_defaults']['reduced_flash']==True)
for k,v in fx['presets'].items():
 for i,l in enumerate(v['layers']):
  pr=f'fx:{k}:{i}:';end=l['lifetime_s'];ck(pr+'bounded_lifetime',0<end<=.32);ck(pr+'alpha',all(0<=p[1]<=1 for p in l['alpha']) and l['alpha'][-1]==[end,0]);ck(pr+'hex_color',len(l['rgba_srgb'])==7 and int(l['rgba_srgb'][1:],16)>=0)
  for c in ['alpha','radius_m','travel_fraction','size_m']:
   if c in l:
    a=np.array(l[c]);ck(pr+c+'_keys',np.isfinite(a).all() and a[0,0]==0 and abs(a[-1,0]-end)<1e-9 and np.all(np.diff(a[:,0])>0))
  if l['shape']=='spark_streaks':ck(pr+'bounded_sparks',len(l['instances'])<=8 and all(np.linalg.norm(x['to_m'])<=.52 for x in l['instances']))
  elif l['shape']=='lightning_polylines':ck(pr+'bounded_bolts',len(l['paths_m'])<=3 and all(len(x)==6 for x in l['paths_m']))
  elif l['shape']=='ring':ck(pr+'ring_geometry',l['segments']==20 and l['radius_m'][-1][1]<=.5)
  else:ck(pr+'glyph_paths',l['shape'] in fx['glyph_normalized_xy_paths'])
report={'scope':'Offline source identity and independent SciPy 120 Hz FK on exact rigid skin; trimesh GLB reimport, face surface sampling, effect curves and references; no engine, runtime, collisions, or creative acceptance.','passed':sum(C.values()),'total':len(C),'failed':[k for k,v in C.items() if not v],'checks':C,'clip_metrics':reports,'asset_metrics':asset_reports};(E/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['passed','total','failed','clip_metrics','asset_metrics']},indent=2));sys.exit(0 if all(C.values()) else 1)
