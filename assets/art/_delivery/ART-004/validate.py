from pathlib import Path
import argparse, json, hashlib, struct, zipfile, io, math
from collections import Counter
import numpy as np
import trimesh as tm
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--art001',type=Path,required=True);p.add_argument('--art002',type=Path,required=True);a=p.parse_args();root=a.output;D=root/'assets/art/_delivery/ART-004';manifest=json.loads((D/'manifest.json').read_text());checks={};details={};sha=lambda b:hashlib.sha256(b).hexdigest()
# Support both a newly built manifest and the compact delivered manifest.
manifest['assets']=[json.loads((root/m['sidecar']).read_text()) if 'sidecar' in m else m for m in manifest['assets']]
def check(group,name,val):checks.setdefault(group,{})[name]=bool(val)
def glb(b):
 magic,ver,length,n,kind=struct.unpack_from('<4sIIII',b);assert magic==b'glTF' and ver==2 and length==len(b) and kind==0x4e4f534a
 return json.loads(b[20:20+n])
def load(b):return tm.load_scene(io.BytesIO(b),file_type='glb',process=False)
def close(x,y):return np.allclose(x,y,atol=2e-6)
def world_tris(s):
 out=[]
 for n in s.graph.nodes_geometry:
  T,g=s.graph.get(n);m=s.geometry[g];v=tm.transform_points(m.vertices,T)
  for f in m.faces:out.append(tuple(sorted(tuple(np.round(x,6)) for x in v[f])))
 return Counter(out)
scenes={}; metas={}
for m in manifest['assets']:
 path=m['path'];id=m['request_id'];b=(root/path).read_bytes();j=glb(b);s=load(b);scenes[path]=s;metas[path]=m
 check(id,'checksum',sha(b)==m['sha256']);check(id,'glb2_header',j['asset']['version']=='2.0');check(id,'geometry_imported',len(s.geometry)>0);check(id,'no_external_uri',not any('uri' in x for x in j.get('buffers',[])+j.get('images',[])));check(id,'unique_node_names',len({x.get('name') for x in j['nodes']})==len(j['nodes']));check(id,'root_present','asset_root' in s.graph.nodes);check(id,'bounds_match',close(s.bounds,m['bounds_m']));check(id,'triangle_count_match',sum(len(s.geometry[s.graph.get(n)[1]].faces) for n in s.graph.nodes_geometry)==m['triangles']);check(id,'material_names_match',set(m['materials'])=={x.get('name') for x in j['materials']});check(id,'ground_origin_or_attachment','/world/' not in path or abs(s.bounds[0,1])<2e-6)
 for n,nd in m['node_transforms'].items():
  T,g=s.graph.get(n);mesh=s.geometry[g];check(id,n+':translation',close(T[:3,3],nd['translation_m']));check(id,n+':rotation',close(T[:3,:3],np.eye(3)));check(id,n+':bounds',close(mesh.bounds,nd['local_bounds_m']));check(id,n+':finite_vertices',np.isfinite(mesh.vertices).all());check(id,n+':nondegenerate_triangles',np.all(mesh.area_faces>1e-12));check(id,n+':indices',mesh.faces.min()>=0 and mesh.faces.max()<len(mesh.vertices));check(id,n+':finite_normals',np.isfinite(mesh.face_normals).all());check(id,n+':material',mesh.visual.material.name==nd['material'])
 for sock in m['sockets']:
  T,_=s.graph.get(sock['node']);check(id,sock['node']+':socket_transform',close(T[:3,3],sock['translation_m']) and close(T[:3,:3],np.eye(3)));check(id,sock['node']+':socket_unit_direction',close(np.linalg.norm(sock['direction_local']),1))
 for i,c in enumerate(m['colliders']):
  check(id,f'collider{i}:node_exists',c['node'] in s.graph.nodes)
  if c['shape']=='box':check(id,f'collider{i}:positive_extents',min(c['size_m'])>0 and np.isfinite(c['center_m']).all())
  else:
   T,g=s.graph.get(c['node']);mesh=s.geometry[g];h=mesh.convex_hull;check(id,f'collider{i}:convex_nonzero',h.is_convex and h.volume>0);check(id,f'collider{i}:hull_bounds',close(np.array(c['vertices_m']).min(0),h.bounds[0]) and close(np.array(c['vertices_m']).max(0),h.bounds[1]))
for name in ['toy_wall','toy_window']:
 p1='assets/art/world/destruction/'+name+'_intact.glb';p2=p1.replace('_intact','_fragments');s1,s2=scenes[p1],scenes[p2];m=metas[p2];g=name+'_pair';check(g,'exact_reassembled_triangle_multiset',world_tris(s1)==world_tris(s2));check(g,'same_bounds',close(s1.bounds,s2.bounds));check(g,'exact_fragment_count',len(m['pairing']['fragments'])==(8 if name=='toy_wall' else 4));check(g,'retained_static_nodes',all(n in s1.graph.nodes and n in s2.graph.nodes for n in m['pairing']['retained_static_nodes']));check(g,'reset_path',m['pairing']['states']['reset']['asset']==p1)
 for f in m['pairing']['fragments']:
  n=f['node'];T,g2=s2.graph.get(n);mesh=s2.geometry[g2];check(g,n+':local_centroid',close(mesh.vertices.mean(0),[0,0,0]));check(g,n+':bounds',close(mesh.bounds,f['bounds_local_m']));check(g,n+':pivot',close(T[:3,3],f['translation_m']));check(g,n+':closed_volume',mesh.copy().process().is_watertight)
with zipfile.ZipFile(a.art001) as z:
 b=z.read('assets/art/characters/stickman_base.glb');rig=json.loads(z.read('assets/art/characters/stickman_base.rig.json'));base=load(b);joint={x['name']:x for x in rig['joint_transforms']};check('rig','exact_dependency_hash',sha(b)==manifest['dependencies'][0]['sha256']);check('rig','18_joints',len(joint)==18);check('rig','head_rest_translation',close(joint['head']['rest_world_translation_m'],[0,1.52,0]));eye=np.vstack([m.vertices for m in base.geometry.values() if m.visual.material.name=='eye'])-np.array([0,1.52,0]);check('rig','source_eyes_found',len(eye)>0)
 # Conservative analytic patch coverage bound: sampled face triangles sag below ideal sphere.
 for name in ['neutral','happy','angry','surprised','worried','dazed']:
  path='assets/art/characters/expressions/'+name+'.glb';s=scenes[path];meta=metas[path];g='face_'+name;T,geo=s.graph.get('face_cover');cover=s.geometry[geo];check(g,'actual_source_eye_xy_inside_patch',np.max(np.linalg.norm(eye[:,:2],axis=1))<.178);check(g,'cover_conservative_depth_in_front_of_source_eyes',np.min(np.sqrt(.248**2-np.sum(eye[:,:2]**2,axis=1))-eye[:,2])>.002);check(g,'cover_front_normals',np.min(cover.face_normals[:,2])>0);check(g,'source_skin_pbr_matches',close(cover.visual.material.baseColorFactor,next(m.visual.material.baseColorFactor for m in base.geometry.values() if m.visual.material.name=='face')));check(g,'eye_xy_inside_untapered_region',np.max(np.linalg.norm(eye[:,:2],axis=1))<.115);check(g,'named_eye_brow_mouth',all(n in s.graph.nodes_geometry for n in ['eye_L','eye_R','brow_L','brow_R','mouth']));check(g,'bone_local_attachment',meta['attachment']['joint']=='head' and close(meta['attachment']['translation_m'],[0,0,0]));check(g,'no_added_character_collision',not meta['colliders']);check(g,'rig_hash',meta['rig']['sha256']==sha(b));
 for name in ['ridge_helmet','harbour_guard','pulse_cuff_L']:
  meta=metas['assets/art/characters/equipment/'+name+'.glb'];g='gear_'+name;check(g,'attachment_joint_exists',meta['attachment']['joint'] in joint);check(g,'rig_hash',meta['rig']['sha256']==sha(b));check(g,'no_added_character_collision',not meta['colliders']);check(g,'uniform_scale',meta['attachment']['inherit_uniform_scale']);check(g,'finite_rest_joint',np.isfinite(joint[meta['attachment']['joint']]['rest_world_translation_m']).all())
# Bumper fixture is checked against the actual prior GLBs, not just the metadata.
p='assets/art/vehicles/damage/front_bumper_fixture.glb';s=scenes[p];meta=metas[p];T,geo=s.graph.get('detachable_bumper');fixture=s.geometry[geo]
with zipfile.ZipFile(a.art002) as z:
 for name,ref in meta['fleet'].items():
  b=z.read(ref['path']);old=load(b);T,g=old.graph.get(ref['source_node']);oldm=old.geometry[g];grp='bumper_'+name;check(grp,'source_hash',sha(b)==ref['sha256']);check(grp,'source_transform',close(T[:3,3],ref['translation_m']) and close(T[:3,:3],np.eye(3)));check(grp,'scale_matches_original_local_bounds',close(fixture.bounds*np.array(ref['scale']),oldm.bounds));check(grp,'world_bounds_match',close(fixture.bounds*np.array(ref['scale'])+np.array(ref['translation_m']),oldm.bounds+T[:3,3]));check(grp,'reset_source_node_exists',ref['source_node'] in old.graph.nodes_geometry)
flat=[v for c in checks.values() for v in c.values()];result={'delivery_id':'ART-004','method':'trimesh independent GLB reimport; raw glTF 2 header/material checks; geometry and numeric compatibility tests using exact ART-001 and ART-002 ZIP inputs; no Godot runtime','total':len(flat),'passed':sum(flat),'failed':len(flat)-sum(flat),'checks':checks,'limitations':['Offline checks do not establish gameplay, runtime import, performance, fracture or active physics. Face patch coverage is analytic with margin, not a runtime skinning test; variant skin color/material match and equipment clipping require runtime review.']};(D/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print({k:result[k] for k in ('total','passed','failed')});print([(g,k) for g,c in checks.items() for k,v in c.items() if not v]);assert result['failed']==0
for m in manifest['assets']:
 m['status']['offline_tested']=True;m['acceptance_evidence']='assets/art/_delivery/ART-004/validation.json';(root/m['path']).with_suffix('.delivery.json').write_text(json.dumps(m,indent=2)+'\n')
manifest['status']='delivered_offline_tested_pending_integration';manifest['validation']={'total':result['total'],'passed':result['passed'],'path':'assets/art/_delivery/ART-004/validation.json'};# compact top-level index with per-asset sidecars
manifest['assets']=[{k:m[k] for k in ('request_id','path','sha256','bytes','triangles','status','description')}|{'sidecar':m['path'].replace('.glb','.delivery.json')} for m in manifest['assets']];(D/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
