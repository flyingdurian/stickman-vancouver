from pathlib import Path
import json,struct,hashlib,sys,math
import numpy as np
import trimesh as tm
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'delivery'
A=ROOT/'assets/art'; D=A/'_delivery/ART-001'; D.mkdir(parents=True,exist_ok=True)
EXPECTED={'root':None,'pelvis':'root','spine':'pelvis','chest':'spine','neck':'chest','head':'neck','upper_arm_L':'chest','forearm_L':'upper_arm_L','hand_L':'forearm_L','upper_arm_R':'chest','forearm_R':'upper_arm_R','hand_R':'forearm_R','thigh_L':'pelvis','shin_L':'thigh_L','foot_L':'shin_L','thigh_R':'pelvis','shin_R':'thigh_R','foot_R':'shin_R'}
FILES={'ART-001A':'characters/stickman_base.glb','ART-001B':'characters/variants.json','ART-001C':'world/canada_place.glb','ART-001D':'world/harbour_centre.glb','ART-001E':'world/steam_clock.glb','ART-001F':'world/street_kit.glb'}
results={}; failures=[]
def check(condition, label,checks):
 checks[label]=bool(condition)
 if not condition:failures.append(label)
def glb(p):
 raw=p.read_bytes();magic,ver,sz=struct.unpack_from('<4sII',raw);assert (magic,ver,sz)==(b'glTF',2,len(raw));n,tag=struct.unpack_from('<I4s',raw,12);assert tag==b'JSON';g=json.loads(raw[20:20+n]);m,tag=struct.unpack_from('<I4s',raw,20+n);assert tag==b'BIN\0';b=raw[28+n:28+n+m];assert len(b)==m and m>=g['buffers'][0]['byteLength'];return g,b
DT={5126:'<f4',5125:'<u4',5123:'<u2'}; NUM={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(g,b,i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];n=a['count']*NUM[a['type']];dt=np.dtype(DT[a['componentType']]);off=v.get('byteOffset',0)+a.get('byteOffset',0);assert off%dt.itemsize==0 and off+n*dt.itemsize<=v.get('byteOffset',0)+v['byteLength']<=len(b);return np.frombuffer(b,dtype=dt,count=n,offset=off).reshape(a['count'],NUM[a['type']])
for id,rel in FILES.items():
 p=A/rel;c={};result={'path':'assets/art/'+rel,'checks':c,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size};results[id]=result
 if p.suffix!='.glb':continue
 g,b=glb(p); scene=tm.load(p,force='scene',process=False);bounds=scene.bounds;nodes=g['nodes'];names={n['name']:i for i,n in enumerate(nodes)}; parents={x:i for i,n in enumerate(nodes) for x in n.get('children',[])}
 result.update(importer=f'trimesh {tm.__version__}, force=scene, process=False',bounds_m=np.round(bounds,6).tolist(),triangles=sum(len(m.faces) for m in scene.geometry.values()),material_names=[m['name'] for m in g['materials']],geometry_primitives=len(scene.geometry))
 check(len(scene.geometry)>0 and np.isfinite(bounds).all(),'independent_loader_nonempty',c);check(abs(bounds[0,1])<1e-6,'ground_origin_y_zero',c);check(len(names)==len(nodes),'unique_node_names',c);check(not g.get('images') and not g.get('textures') and all('uri' not in x for x in g['buffers']),'no_external_textures_or_buffers',c)
 valid=True;total=0
 for mesh in g['meshes']:
  for prim in mesh['primitives']:
   pos=acc(g,b,prim['attributes']['POSITION']);norm=acc(g,b,prim['attributes']['NORMAL']);ix=acc(g,b,prim['indices']).ravel();total+=len(ix)//3
   valid &= len(ix)%3==0 and ix.max()<len(pos) and len(norm)==len(pos) and np.isfinite(pos).all() and np.isfinite(norm).all() and np.allclose(np.linalg.norm(norm,axis=1),1,atol=1e-5) and prim['material']<len(g['materials'])
   pa=g['accessors'][prim['attributes']['POSITION']];valid &= np.allclose(pos.min(axis=0),pa['min']) and np.allclose(pos.max(axis=0),pa['max'])
 check(valid,'primitive_indices_normals_materials_bounds_valid',c);check(total==result['triangles'],'triangle_count_matches_importer',c)
 side=p.with_suffix('.rig.json' if id=='ART-001A' else '.colliders.json');meta=json.loads(side.read_text());check(all(x['node'] in names for x in meta['collision_proxies']),'collider_node_references_exist',c);check(set(meta['materials'])==set(result['material_names']),'material_metadata_matches',c)
 check(all(n in scene.graph.nodes for n in names),'named_nodes_survive_independent_import',c)
 if id=='ART-001A':
  check(abs(bounds[1,1]-1.75)<1e-6,'height_exact_1_75m',c);check(np.allclose(bounds[0,0],-bounds[1,0],atol=1e-6),'centred_feet_and_symmetric_x_bounds',c)
  sk=g['skins'][0];joints=sk['joints'];j_names=[nodes[x]['name'] for x in joints];check(set(j_names)==set(EXPECTED) and len(j_names)==18,'exact_18_joint_names',c)
  check(all((nodes[parents[names[n]]]['name'] if names[n] in parents else None)==par for n,par in EXPECTED.items()),'exact_joint_parent_hierarchy',c)
  check(set(x['node'] for x in meta['collision_proxies'])==set(EXPECTED)-{'root'},'all_17_physical_joints_have_collision_proxies',c)
  world={};
  for j in joints:
   n=nodes[j];m=np.eye(4);m[:3,3]=n['translation'];world[j]=world[parents[j]]@m if j in parents else m
  ib=acc(g,b,sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);check(len(ib)==len(joints) and all(np.allclose(world[j]@ib[i],np.eye(4),atol=1e-6) for i,j in enumerate(joints)),'all_inverse_bind_matrices_identity_in_rest_pose',c)
  check(all(np.allclose(world[names[x['name']]][:3,3],x['rest_world_translation_m'],atol=1e-6) and np.allclose(nodes[names[x['name']]]['translation'],x['local_translation_m']) for x in meta['joint_transforms']),'sidecar_joint_transforms_match_glb',c)
  skmesh=[n for n in nodes if n.get('skin')==0];check(len(skmesh)==1,'one_shared_skin_mesh_node',c);valid=True;used=set();rest_max=0;pose_max=0;unaffected_max=0
  # Numerically evaluate skin with a 30-degree upper-arm joint rotation in its local XY plane.
  arm=names['upper_arm_L'];ang=math.pi/6;rot=np.array([[math.cos(ang),-math.sin(ang),0,0],[math.sin(ang),math.cos(ang),0,0],[0,0,1,0],[0,0,0,1]]);posed={}
  for j in joints:
   m=np.eye(4);m[:3,3]=nodes[j]['translation'];m=m@rot if j==arm else m;posed[j]=posed[parents[j]]@m if j in parents else m
  moving={'upper_arm_L','forearm_L','hand_L'}
  for prim in g['meshes'][skmesh[0]['mesh']]['primitives']:
   attrs=prim['attributes'];pos=acc(g,b,attrs['POSITION']);ji=acc(g,b,attrs['JOINTS_0']);w=acc(g,b,attrs['WEIGHTS_0']);valid &= ji.max()<len(joints) and np.allclose(w[:,0],1) and np.allclose(w[:,1:],0);used.update(ji[:,0].tolist());v=np.c_[pos,np.ones(len(pos))]
   for k in np.unique(ji[:,0]):
    mask=ji[:,0]==k;w0=(world[joints[k]]@ib[k]@v[mask].T).T[:,:3];w1=(posed[joints[k]]@ib[k]@v[mask].T).T[:,:3];rest_max=max(rest_max,float(np.abs(w0-pos[mask]).max()));delta=float(np.linalg.norm(w1-pos[mask],axis=1).max())
    if j_names[k] in moving:pose_max=max(pose_max,delta)
    else:unaffected_max=max(unaffected_max,delta)
  check(valid and used==set(range(1,18)),'one_weight_per_vertex_all_body_joints_used',c);check(rest_max<1e-6 and pose_max>.1 and unaffected_max<1e-6,'numerical_pose_test_left_arm_only',c);result['pose_test']={'rest_max_abs_error_m':rest_max,'left_arm_max_displacement_m':pose_max,'other_body_max_displacement_m':unaffected_max,'method':'evaluate weighted vertices with rest vs 30-degree arm rotation; not an engine animation/physics test'}
 if id=='ART-001C':check(all(f'sail_{i:02d}' in names for i in range(1,6)) and sum(x.startswith('sail_') for x in names)==5,'five_distinct_sail_nodes',c)
 if id=='ART-001D':check(all(x in names for x in ['office_podium','tower_shaft','observation_deck','antenna']),'tower_and_observation_deck_nodes',c)
 if id=='ART-001E':check(all('face_'+x in names for x in ['front','right','back','left']),'four_clock_faces',c);sock=meta['sockets'][0];check(sock['name']=='steam_emitter' and np.allclose(nodes[names['steam_emitter']]['translation'],sock['translation_m']) and nodes[names['steam_emitter']]['extras']['direction']==sock['direction'],'steam_socket_transform_matches',c)
 if id=='ART-001F':
  mods=meta['modules'];check({m['id'] for m in mods}=={'lamppost','bollard','curb','street_sign','storefront','door'},'six_module_roots',c);check(all(np.allclose(nodes[names[m['node']]]['translation'],m['stage_translation_m']) for m in mods),'stage_offsets_match',c)
  good=True
  for m in mods:
   for s in m['sockets']:
    n=nodes[names[s['name']]];good &= np.allclose(n['translation'],s['translation_m']) and n['extras']['direction']==s['direction'] and parents[names[s['name']]]==names[m['node']]
  check(good,'module_socket_transforms_match',c);check(parents[names['door_leaf']]==names['door_hinge'],'door_leaf_moves_with_hinge',c)
  # Verify each module's mesh world bounds start on the ground after staging, using imported graph descendants.
  for mod in mods:
   parent=mod['node'];desc=scene.graph.transforms.children;stack=[parent];geoms=[]
   while stack:
    n=stack.pop();stack.extend(desc.get(n,[]));tr,geo=scene.graph.get(n)
    if geo is not None:geoms.append(tm.transform_points(scene.geometry[geo].vertices,tr))
   check(bool(geoms) and abs(np.concatenate(geoms)[:,1].min())<1e-6,f'{parent}_local_ground_origin',c)
# Variant compatibility tests.
v=json.loads((A/FILES['ART-001B']).read_text());c=results['ART-001B']['checks'];rig=json.loads((A/'characters/stickman_base.rig.json').read_text());mats=set(rig['materials']);catalog=v['accessory_catalog'];variants=v['variants']
check(len(variants)==6 and len({x['id'] for x in variants})==6,'six_unique_civilian_variants',c);check(all(x['base_rig']==v['base_rig']=='assets/art/characters/stickman_base.glb' and x['proportions']['joint_offsets_unchanged'] for x in variants),'same_rig_no_joint_mutation',c);check(all(.88<=x['uniform_scale']<=1.12 and np.isclose(x['nominal_height_m'],1.75*x['uniform_scale'],atol=1e-4) for x in variants),'all_scales_in_contract_range',c);check(all(set(x['material_overrides_srgb_hex'])<=mats and set(x['accessory_ids'])<=set(catalog) for x in variants),'palette_slots_and_accessory_ids_resolve',c);check(all(k=='none' or (a['attach_joint'] in EXPECTED and all(p['material_slot'] in mats for p in a['primitives'])) for k,a in catalog.items()),'accessory_attachment_joints_and_slots_resolve',c)
for r in results.values():r['status']='tested' if all(r['checks'].values()) else 'failed'
report={'contract_version':'0.3','results':results,'summary':{'checks_passed':sum(sum(r['checks'].values()) for r in results.values()),'checks_total':sum(len(r['checks']) for r in results.values()),'failures':failures},'limitations':['Independent trimesh import confirms geometry/materials/nodes, not Godot import or gameplay.','Binary accessor and numerical skin checks are independent of the mesh loader; Khronos validator not installed.','No visual approval, in-engine ragdoll, animation, socket interaction, collision behavior or performance test.','Variant runtime format/adapter not defined; accessory primitives are descriptive JSON, not separately imported meshes.']}
(D/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['summary']));print([(i,r['status'],r.get('triangles')) for i,r in results.items()]);assert not failures,failures
