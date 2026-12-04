#!/usr/bin/env python3
"""Independent import plus structural and numeric checks. python validate.py REPO_ROOT ART002_ROOT"""
import sys,json,hashlib,struct,math
from pathlib import Path
import numpy as np,trimesh
from scipy.spatial.transform import Rotation
ROOT=Path(sys.argv[1]); FLEET=Path(sys.argv[2]);ART=ROOT/'assets/art';OUT=ART/'_delivery/ART-003';results={};checks=0
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def glb(p):
 b=p.read_bytes();magic,ver,sz=struct.unpack_from('<4sII',b);assert (magic,ver,sz)==(b'glTF',2,len(b));n,kind=struct.unpack_from('<I4s',b,12);assert kind==b'JSON';return json.loads(b[20:20+n])
def matrix(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 M=np.eye(4);M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
for p in sorted([*ART.glob('world/interaction_props/*.glb'),*ART.glob('world/festival_kit/*.glb')]):
 side=p.with_suffix('.delivery.json');d=json.loads(side.read_text());j=glb(p);s=trimesh.load(p,force='scene',process=False);ns={n['name']:n for n in j['nodes']};root=ns['asset_root'];children={j['nodes'][i]['name'] for i in root.get('children',[])};b=s.bounds;cs=d['colliders'];r={}
 def ck(k,v):r[k]=bool(v)
 ck('sha256',sha(p)==d['sha256']);ck('independent_import',len(s.geometry)>0);ck('bounds_match',np.allclose(b,d['bounds_m'],atol=1e-6));ck('ground_origin',abs(b[0,1])<1e-6 and np.allclose(matrix(root),np.eye(4)));ck('unique_node_names',len(ns)==len(j['nodes']));ck('no_external_resources',not j.get('images') and all('uri' not in x for x in j['buffers']));ck('materials_match',set(x['name'] for x in j['materials'])==set(d['materials']));ck('triangle_count',sum(len(m.faces) for m in s.geometry.values())==d['triangles'] and d['triangles']<=1500);ck('geometry_finite_nonzero',all(np.isfinite(m.vertices).all() and np.all(m.area_faces>1e-12) and np.isfinite(m.face_normals).all() and m.faces.min()>=0 and m.faces.max()<len(m.vertices) for m in s.geometry.values()));ck('motion_class',d['motion_class_suggestion'] in ['static','movable'] and (d['mass_class_suggestion']=='anchored')==(d['motion_class_suggestion']=='static'));ck('proxy_unique',len({c['id'] for c in cs})==len(cs));ck('proxy_budget',0<len(cs)<=6)
 for c in cs:
  lo=np.array(c['center_m'])-np.array(c['size_m'])/2;hi=np.array(c['center_m'])+np.array(c['size_m'])/2
  ck(c['id']+'_valid',c['node']=='asset_root' and c['shape']=='box' and np.all(np.array(c['size_m'])>0) and np.isfinite(lo).all() and np.isfinite(hi).all() and np.all(lo>=b[0]-.06) and np.all(hi<=b[1]+.06))
 ck('proxy_ground_contact',abs(min(c['center_m'][1]-c['size_m'][1]/2 for c in cs))<.001)
 for x in d['sockets']:
  n=x['node'];ck(n+'_transform',n in children and np.allclose(matrix(ns[n])[:3,3],x['translation_m']) and np.allclose(matrix(ns[n])[:3,:3],np.eye(3)) and np.isclose(np.linalg.norm(x['direction_local']),1))
 results[d['request_id']]={'asset':d['path'],'checks':r,'triangles':d['triangles'],'bounds_m':d['bounds_m'],'proxy_count':len(cs),'pass':all(r.values())}
 if all(r.values()):d['status']='delivered_offline_tested_pending_integration';side.write_text(json.dumps(d,indent=2)+'\n')
fixture=ART/'vehicles/fixtures/ART-003_pose_fixtures.json';d=json.loads(fixture.read_text());r={}
for v in d['vehicles']:
 p=FLEET/v['asset'];name=p.stem;side=p.with_suffix('.delivery.json');ref=json.loads(side.read_text());j=glb(p);s=trimesh.load(p,force='scene',process=False);ns={n['name']:n for n in j['nodes']};root=ns['asset_root'];children={j['nodes'][i]['name'] for i in root['children']};r[name+'_source_hashes']=sha(p)==v['asset_sha256'] and sha(side)==v['source_sidecar_sha256'];r[name+'_original_import']=bool(s.geometry);r[name+'_socket_count']=v['socket_expectations']==ref['sockets'];
 for sock in v['socket_expectations']:
  n=sock['node'];r[name+'_'+n+'_socket']=n in children and np.allclose(matrix(ns[n])[:3,3],sock['translation_m']) and np.allclose(matrix(ns[n])[:3,:3],Rotation.from_quat(sock['rotation_xyzw']).as_matrix());
 for frame in v['frames']:
  label=name+'_'+frame['id'];r[label+'_all_pivots']=set(frame['nodes'])==set(ref['door_nodes']+ref['wheel_nodes']);r[label+'_travel']=np.isclose(math.radians(frame['wheel_spin_deg'])*v['wheel_radius_m'],frame['reference_travel_m'])
  for n,t in frame['nodes'].items():
   R=Rotation.from_quat(t['rotation_xyzw']);pos=matrix(ns[n])[:3,3];r[label+'_'+n+'_transform']=n in children and np.allclose(pos,t['translation_m']) and abs(np.linalg.norm(t['rotation_xyzw'])-1)<1e-6
   if 'door' in n:
    sign=1 if '_L_' in n else -1;c=np.array(next(x['center_m'] for x in ref['colliders'] if x['node']==n));expected=pos+R.apply(c);base=pos+c;r[label+'_'+n+'_outward']=np.allclose(expected,t['expected_proxy_center_root_m'],atol=1e-6) and (sign*(expected[0]-base[0])>0 if frame['door_open_deg_unsigned'] else np.allclose(expected,base));r[label+'_'+n+'_angle']=np.allclose(R.as_matrix(),Rotation.from_euler('y',-sign*frame['door_open_deg_unsigned'],degrees=True).as_matrix(),atol=1e-6)
   else:
    angle=frame['front_steer_deg'] if 'front' in n else 0;expected=Rotation.from_euler('y',angle,degrees=True)*Rotation.from_euler('x',frame['wheel_spin_deg'],degrees=True);r[label+'_'+n+'_rotation']=np.allclose(R.as_matrix(),expected.as_matrix(),atol=1e-6) and np.allclose(R.apply([1,0,0]),t['expected_axle_root'],atol=1e-6)
results['ART-003I']={'asset':str(fixture.relative_to(ROOT)),'checks':{k:bool(v) for k,v in r.items()},'pass':all(r.values()),'vehicle_count':3,'frames_per_vehicle':6}
if results['ART-003I']['pass']:
 p=fixture.with_suffix('.delivery.json');m=json.loads(p.read_text());m['status']='delivered_offline_tested_pending_integration';p.write_text(json.dumps(m,indent=2)+'\n')
count=sum(len(r['checks']) for r in results.values());passed=sum(sum(r['checks'].values()) for r in results.values());report={'contract_version':'0.3','validator':'trimesh '+trimesh.__version__+' independent GLB import, raw JSON hierarchy, scipy Rotation independent pose math','checks_passed':passed,'checks_total':count,'results':results,'blocked':['production engine import and frame-time benchmark','physics contacts, impulses, tunneling, mass/constraint tuning','crowd navigation and festival layout','actual door/wheel animation, seat IK, entry abort and runtime ownership','creative approval']};(OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(passed,count);print([(k,[c for c,v in x['checks'].items() if not v]) for k,x in results.items() if not x['pass']]);assert passed==count
