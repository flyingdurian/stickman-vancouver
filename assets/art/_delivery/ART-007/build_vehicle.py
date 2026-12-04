"""ART-007 modular sedan artwork. Usage: python build_vehicle.py ART002_REPO OUTPUT_REPO.
Original ART-002 mesh derivative, no physics or engine implementation."""
import sys,json,hashlib,copy,math
from pathlib import Path
import numpy as np,trimesh
from trimesh.visual.material import PBRMaterial
D=Path(sys.argv[1]); O=Path(sys.argv[2]); A=O/'assets/art/vehicles/damage/ART-007'; A.mkdir(parents=True,exist_ok=True)
source=D/'assets/art/vehicles/sedan.glb'; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='043151a08fb339fed528e4817e884f03172ec411d5e9887ef02ab51095cd58a0'
s=trimesh.load(source,force='scene',process=False); source_meta=json.loads((source.with_suffix('.delivery.json')).read_text());
parts={n:(s.graph.get(n)[0],s.geometry[s.graph.get(n)[1]]) for n in s.graph.nodes_geometry}
def mat(name,rgba,metal=.0):return PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=metal,roughnessFactor=.65)
dark=mat('exposed_dark_inner',[30,39,43,255],.2); metal=mat('exposed_metal',[115,126,128,255],.5); cracked=mat('broken_lens_shadow',[37,43,48,255],.15)
def mesh(v,f,material):
 m=trimesh.Trimesh(vertices=v,faces=f,process=False);m.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(material));return m

def split(m,faces,thick=False):
 f=m.faces[faces]; idx=np.unique(f); remap=np.full(len(m.vertices),-1);remap[idx]=np.arange(len(idx));v=m.vertices[idx].copy();f=remap[f];
 if thick:
  # edge-closed thin panel (original upper-surface triangles plus underside)
  edges={}
  for row in f:
   for i,j in zip(row,np.roll(row,-1)):
    k=tuple(sorted((int(i),int(j))));edges.setdefault(k,[]).append((int(i),int(j)))
  n=len(v);lower=v.copy();lower[:,1]-=.025; ff=[*f.tolist(),*(f[:,::-1]+n).tolist()]
  for e in edges.values():
   if len(e)==1:
    i,j=e[0];ff.extend([[j,i,i+n],[j,i+n,j+n]])
  v=np.vstack([v,lower]);f=np.array(ff)
 return mesh(v,f,m.visual.material)
def subdiv(m,n):
 v,f=m.vertices.copy(),m.faces.copy()
 for _ in range(n):v,f=trimesh.remesh.subdivide(v,f)
 return mesh(v,f,m.visual.material)
def deform_world(m,T,fn,n=0):
 m=subdiv(m,n) if n else m.copy();w=trimesh.transform_points(m.vertices,T);v=trimesh.transform_points(fn(w),np.linalg.inv(T));return mesh(v,m.faces,m.visual.material)
def transform(x):t=np.eye(4);t[:3,3]=x;return t

def add_box(scene,name,center,size,material):
 m=trimesh.creation.box(extents=size);m.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(material));scene.add_geometry(m,node_name=name,geom_name=name,transform=transform(center));return m

def info(scene,name,parent,src=None,detachable=False):
 T,g=scene.graph.get(name);m=scene.geometry[g]; b=m.bounds;return {'node':name,'source_node':src,'attach_parent':parent,'rest_vehicle_matrix_row_major':T.tolist(),'rest_node_local_matrix_row_major':(np.linalg.inv(s.graph.get(parent)[0])@T).tolist() if parent!='asset_root' else T.tolist(),'local_bounds_m':b.tolist(),'detachable':detachable,'detached_proxy':{'shape':'box','center_m':b.mean(0).tolist(),'size_m':np.maximum(b[1]-b[0],.018).tolist()} if detachable else None,'triangles':len(m.faces)}
region_nodes={}
for side in ('L','R'):
 region_nodes['side_'+side]=[n for n in parts if n.startswith(('door_front_'+side+'_pivot_','door_rear_'+side+'_pivot_')) or n in ['side_sill_'+side,'mirror_'+side]]
region_nodes['front']=[n for n in parts if n=='front_deck' or n.startswith(('headlamp_','front_bumper','front_plate','front_grille','grille_bar_'))]
region_nodes['rear']=[n for n in parts if n=='rear_deck' or n.startswith(('taillamp_','rear_bumper','rear_plate'))]
assert len(set(sum(region_nodes.values(),[])))==sum(map(len,region_nodes.values()))
# Partition original lower trim into independent visual end pieces plus a retained center.
# Only once at initialization, hide source underbody and install all four S0 modules plus center.
underT,under=parts['underbody']; assert np.allclose(underT,np.eye(4));
def slice_z(m,z,side):
 q=trimesh.intersections.slice_mesh_plane(m,[0,0,side],[0,0,z],cap=False);q.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(under.visual.material));return q
ends={'front':slice_z(under,1.12,1),'rear':slice_z(under,-1.54,-1)};center=slice_z(slice_z(under,1.12,-1),-1.54,1)
cs=trimesh.Scene(base_frame='asset_root');cs.add_geometry(center,node_name='underbody_center',geom_name='underbody_center');cp=A/'sedan_underbody_center.glb';cp.write_bytes(cs.export(file_type='glb'))
base_adapter={'hide_source_nodes':['underbody'],'path':str(cp.relative_to(O)),'sha256':sha(cp),'nodes':[info(cs,'underbody_center','asset_root')],'triangles':len(center.faces),'bounds_m':cs.bounds.tolist()}
module_map={}; metrics={}

for region in ['front','rear','side_L','side_R']:
 stages={}; original=region_nodes[region]
 for stage in (0,1,2):
  scene=trimesh.Scene(base_frame='asset_root'); rows=[]; strength=[0,.52,1][stage]
  def fn_end(w,hood=False):
   v=w.copy();sign=1 if region=='front' else -1;z=sign*w[:,2];base=1.12 if sign==1 else 1.54;u=np.clip((z-base)/(2.34-base),0,1);x=w[:,0];
   # staged local crumple; stronger offset on left front / right rear, actual silhouette change
   skew=.82+.18*sign*x/.90;v[:,2]-=sign*strength*.53*u**1.35*skew;v[:,0]+=strength*.095*sign*u*u
   v[:,1]+=strength*(.06*u+(.30 if hood else .035)*np.sin(np.pi*u)**1.25*(.83+.17*np.cos(3*x)))
   if hood:v[:,1]+=strength*.055*np.sin(4*np.pi*u)*np.sin(np.pi*u)
   return v
  def fn_side(w,skin=False):
   v=w.copy();sgn=1 if region.endswith('L') else -1;z=w[:,2];y=w[:,1]; envelope=np.exp(-((z+.27)/.70)**2);vertical=np.exp(-((y-.80)/.18)**2); v[:,0]-=sgn*strength*(.31 if skin else .13)*envelope*vertical; v[:,1]+=strength*.06*np.sin(z*6)*envelope*vertical;return v
  def add(n,m,T,parent='asset_root',src=None,det=False):
   scene.add_geometry(m,node_name=n,geom_name=n,transform=T);rows.append(info(scene,n,parent,src,det))
  if region in ends:
   underpart=ends[region].copy();underpart=deform_world(underpart,np.eye(4),fn_end,2) if stage else underpart
   add(region+'_underbody',underpart,np.eye(4))
  for n in original:
   T,m=parts[n];parent='asset_root'
   if n.startswith('door_'):parent=n.rsplit('_',1)[0]
   if n.endswith('_deck'):
    upper=m.face_normals[:,1]>.65; shell=split(m,~upper);hood=split(m,upper,True)
    if stage:shell=deform_world(shell,T,fn_end,2);hood=deform_world(hood,T,lambda w:fn_end(w,True),3)
    add(n,shell,T,src=n)
    pivot=np.array([0,.91,1.12 if region=='front' else -1.54]); ht=transform(pivot);hood.apply_translation(-pivot);add('front_hood' if region=='front' else 'rear_trunk_lid',hood,ht,det=True)
    # dark backing deliberately below hood, visible on detachment; no real structural detail
    center=np.array([0,.64,1.69 if region=='front' else -1.90]);center=fn_end(center[None,:])[0] if stage else center
    inner=trimesh.creation.box(extents=[1.22,.18,.69 if region=='front' else .46]);inner.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(dark));add(region+'_inner_bay',inner,transform(center))
    continue
   det=n.startswith(('headlamp_','taillamp_','front_bumper','rear_bumper','mirror_'))
   if stage and region in ('front','rear'):
    mm=deform_world(m,T,fn_end,2 if 'bumper' in n else 1)
    if 'bumper' in n:
     # extra pronounced bow, angular off-centre buckle
     v=mm.vertices.copy();v[:,1]+=strength*(.12*np.sin((v[:,0]+.28)*4.2));v[:,2]+=(1 if region=='front' else -1)*strength*.10*np.cos(v[:,0]*6);mm=mesh(v,mm.faces,m.visual.material)
    if 'lamp_' in n and n.endswith('L' if region=='front' else 'R'):
     # expose dark housing, leave separate uneven broken lens shard at same socket
     housing=mm.copy();housing.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(cracked));add(n+'_housing',housing,T)
     v=mm.vertices.copy();cent=v.mean(0);v[:,0]=cent[0]+(v[:,0]-cent[0])*(.62 if stage==1 else .36);v[:,0]+=strength*.075;v[:,1]+=strength*.035;v[:,2]+=(1 if region=='front' else -1)*.025;mm=mesh(v,mm.faces,m.visual.material)
   elif stage:
    mm=deform_world(m,T,lambda w:fn_side(w,n.endswith('_skin')),3 if n.endswith('_skin') else 1)
    if n.startswith('mirror_'):
     v=mm.vertices.copy();v=trimesh.transform_points(v,trimesh.transformations.rotation_matrix(strength*.45,[0,0,1]));mm=mesh(v,mm.faces,m.visual.material)
   else:mm=m.copy()
   # A cut-out subset of actual deformed triangles gets the exposed-metal crease material.
   # The remaining skin and metal triangles do not overlap. This is not a colored full-car swap.
   if stage and region.startswith('side_') and n.endswith('_skin'):
    wc=trimesh.transform_points(mm.triangles_center,T);sgn=1 if region.endswith('L') else -1
    nz=mm.face_normals[:,0]*sgn; local=mm.triangles_center; zc=wc[:,2]; yc=wc[:,1]
    stripe=(nz>.22)&(abs(yc-(.775+.055*np.sin(zc*7)))<(.018 if stage==1 else .043))&(abs(zc+.24)<(.45 if stage==1 else .83))
    if stripe.any() and (~stripe).any():
     patch=split(mm,stripe);patch.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(metal if stage==2 else dark));add(n+'_scrape',patch,T,parent)
     mm=split(mm,~stripe)
   add(n,mm,T,parent,n,det)
  path=A/f'sedan_{region}_s{stage}.glb';path.write_bytes(scene.export(file_type='glb'));stages[str(stage)]={'path':str(path.relative_to(O)),'sha256':sha(path),'nodes':rows,'bounds_m':scene.bounds.tolist(),'triangles':sum(x['triangles'] for x in rows)}
  metrics[f'{region}_{stage}']={'triangles':stages[str(stage)]['triangles'],'bounds_m':scene.bounds.tolist()}
 module_map[region]={'hide_source_nodes':original,'stages':stages}
pack={'request_id':'ART-007A','version':'0.3','id_status':'proposed art adapter; lead approves','source':{'path':'assets/art/vehicles/sedan.glb','sha256':sha(source),'git_blob_sha':'9ebdbf80525549a635a0b0091039c5638605339a','wheelbase_m':2.7,'wheel_radius_m':.33},'units':'metres, +Y up, +Z forward; actor L=+X','base_adapter':base_adapter,'regions':module_map,'preserved_source_pivots':source_meta['node_transforms'],'stage_semantics':{'0':'intact modular replacement','1':'moderate sculpted deformation','2':'severe sculpted deformation with broken lens and displaced panels'},'detachment_groups':{'front_bumper':['front_bumper','front_plate'],'rear_bumper':['rear_bumper','rear_plate'],'front_hood':['front_hood'],'rear_trunk_lid':['rear_trunk_lid'],'headlamp_L':['headlamp_L'],'headlamp_R':['headlamp_R'],'taillamp_L':['taillamp_L'],'taillamp_R':['taillamp_R'],'mirror_L':['mirror_L'],'mirror_R':['mirror_R']},'binding':['Initialize modular setup once: hide source underbody, install base_adapter center plus each region S0. Keep original cabin, wheels, pivots, sockets and untouched mesh nodes. Hide only listed source mesh nodes per region.','Select exactly one stage GLB per region; attach each mesh to specified source parent using rest_node_local_matrix_row_major; do not instance module root plus reparented meshes simultaneously.','On transition replace only region meshes. Capture current source parent world transform * provided local matrix when detaching named part. Hide attached instance; instantiate same mesh as visual detached body. For bumper detachment also move/hide its plate using the detachment group; retain relative world transform. No duplicate collectible.','Stage transitions, interpolation/collision/impulses/handling/debris budgets are lead-owned; no global root scaling. Preserve actor/vehicle scale and existing door articulation.','Detached hood leaves dark bay and exposed shell; broken lamps use separate housing and lens geometry. Lower trim is partitioned so front/rear ends crumple independently. Original bumper fixture from ART-004 preserved, use one bumper instance only.','Proxy boxes are conservative visual bounds for detached pieces, not vehicle occupancy or damage physics. No real engineering or safety simulation. Stage assets are discrete swaps, not dynamic deformation.'],'provenance':'Original ART-002 source meshes plus authored toy damage sculpt, no external assets; intended project commercial redistribution.'}
(A/'sedan_damage_map.json').write_text(json.dumps(pack,indent=2)+'\n');print(json.dumps(metrics,indent=2))
