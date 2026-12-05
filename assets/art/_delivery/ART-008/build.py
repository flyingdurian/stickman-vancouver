import json,hashlib,sys,copy,math
from pathlib import Path
import numpy as np,trimesh
from trimesh.visual.material import PBRMaterial
from scipy.spatial import ConvexHull
D=Path(sys.argv[1]); O=Path(sys.argv[2]); A=O/'assets/art/vehicles/damage/ART-008'; E=O/'assets/art/_delivery/ART-008'; A.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
oldp=D/'assets/art/vehicles/damage/ART-007/sedan_damage_map.json'; old=json.loads(oldp.read_text()); source=D/old['source']['path']; assert sha(source)==old['source']['sha256']; src=trimesh.load(source,force='scene',process=False)
mat=lambda name,c:PBRMaterial(name=name,baseColorFactor=c,roughnessFactor=.75,metallicFactor=.25,doubleSided=True)
metal=mat('folded_bare_metal',[114,133,140,255]); dark=mat('wreck_dark',[40,48,53,255]); glass=mat('broken_glass_teal',[91,157,164,255]); crack=mat('crack_bright',[194,224,223,255]); rust=mat('exposed_bay_copper',[132,83,51,255]);
def mesh(v,f,m):
 q=trimesh.Trimesh(vertices=v,faces=f,process=False);q.visual=trimesh.visual.TextureVisuals(material=copy.deepcopy(m));return q

def Tpos(p): t=np.eye(4);t[:3,3]=p;return t

def entry(sc,n):
 T,g=sc.graph.get(n);return T,sc.geometry[g]

def box(c,size,m):
 q=trimesh.creation.box(extents=size);q.apply_translation(c);q.visual=trimesh.visual.TextureVisuals(material=m);return q

def deform(q,T,fn,sub=0):
 v,f=q.vertices.copy(),q.faces.copy()
 for _ in range(sub):v,f=trimesh.remesh.subdivide(v,f)
 w=trimesh.transform_points(v,T);return mesh(trimesh.transform_points(fn(w),np.linalg.inv(T)),f,q.visual.material)

def add(sc,n,q,T,parent='asset_root',group=None):
 sc.add_geometry(q,node_name=n,geom_name=n,transform=T); b=q.bounds; P=src.graph.get(parent)[0] if parent!='asset_root' else np.eye(4); return {'node':n,'attach_parent':parent,'rest_vehicle_matrix_row_major':T.tolist(),'rest_node_local_matrix_row_major':(np.linalg.inv(P)@T).tolist(),'local_bounds_m':b.tolist(),'triangles':len(q.faces),'component_id':group,'detached_proxy':{'shape':'box','center_m':b.mean(0).tolist(),'size_m':np.maximum(b[1]-b[0],.012).tolist()} if group else None}

def save(sc,rows,name):
 p=A/(name+'.glb');p.write_bytes(sc.export(file_type='glb'));return {'path':str(p.relative_to(O)),'sha256':sha(p),'nodes':rows,'bounds_m':sc.bounds.tolist(),'triangles':sum(x['triangles'] for x in rows)}

regions={}; groups={k:list(v) for k,v in old['detachment_groups'].items()}; glass_sources={n:n for n in ['windshield','rear_window']}; wheel_sources={}; all_source_nodes=set(src.graph.nodes_geometry)
for end in ('front','rear'):
 for side in ('L','R'):
  name=f'door_{end}_{side}';p=name+'_pivot';glass_sources[f'side_window_{end}_{side}']=p+'_window';groups[name]=[p+'_skin',p+'_handle',p+'_skin_scrape',p+'_inner_frame',p+'_window',p+'_window_cracks',p+'_window_shards'];wheel_sources[f'wheel_{end}_{side}']=[n for n in all_source_nodes if n.startswith(f'wheel_{end}_{side}_pivot_')];groups[f'wheel_{end}_{side}']=sorted(wheel_sources[f'wheel_{end}_{side}'])
for region,rec in old['regions'].items():
 st=rec['stages']['2']; p=D/st['path'];assert sha(p)==st['sha256']; sc0=trimesh.load(p,force='scene',process=False); meta={x['node']:x for x in st['nodes']};stages={}; extra=[n for n in all_source_nodes if n.startswith('fender_'+region+'_')] if region in ('front','rear') else []
 for stage in (3,4,5):
  strength={3:.38,4:.70,5:1}[stage];sc=trimesh.Scene(base_frame='asset_root');rows=[]
  def fn(w):
   v=w.copy();x,y,z=w.T
   if region in ('front','rear'):
    s=1 if region=='front' else -1; u=np.clip((s*z-(1.03 if s==1 else 1.48))/.83,0,1); v[:,2]-=s*strength*.50*u*(.9+.1*np.sin(x*5));v[:,1]+=strength*(.16*np.sin(u*np.pi)+.10*np.sin(5*u*np.pi)*u+.09*u);v[:,0]+=s*strength*.13*u*np.sin(3*x+1)
   else:
    s=1 if region.endswith('L') else -1; u=np.exp(-((z+.24)/.88)**2);v[:,0]-=s*strength*.36*u*np.exp(-((y-.79)/.24)**2);v[:,1]+=strength*.12*np.sin(z*8)*u
   return v
  for n in sorted(sc0.graph.nodes_geometry):
   if n.endswith('_window'):continue # independent glass layer
   T,q=entry(sc0,n);m=meta[n];parent=m['attach_parent']; group=next((k for k,ns in groups.items() if n in ns),None)
   if n.startswith('door_'):group=n.split('_pivot')[0]
   if n.endswith('_inner_bay'): # leave dark cavity below folded metal
    new=deform(q,T,fn,1)
   else:new=deform(q,T,fn,1 if len(q.faces)<100 else 0)
   rows.append(add(sc,n,new,T,parent,group))
  for n in sorted(extra):
   T,q=entry(src,n);rows.append(add(sc,n,deform(q,T,fn,1),T))
  if region in ('front','rear'):
   # stylized exposed frame rails, crushed radiator / cargo ribs, not engineering model
   s=1 if region=='front' else -1
   for i,x in enumerate((-.49,.49)):
    q=box([x,.64,s*(1.45 if s==1 else 1.68)],[.13,.14,.51 if s==1 else .32],metal);q=deform(q,np.eye(4),fn,1);rows.append(add(sc,f'{region}_exposed_rail_{i}',q,np.eye(4)))
   for i in range(4):
    q=box([0,.72+.043*i,s*(1.51 if s==1 else 1.76)],[.82,.025,.16],rust if i%2 else metal);q=deform(q,np.eye(4),fn,1);rows.append(add(sc,f'{region}_bay_rib_{i}',q,np.eye(4)))
  else:
   for end in ('front','rear'):
    group=f'door_{end}_{region[-1]}';parent=group+'_pivot';T=src.graph.get(parent)[0];sgn=1 if region.endswith('L') else -1
    q=box([sgn*.025,-.13,-.61],[.035,.07,1.03],metal);q=deform(q,T,fn,2);rows.append(add(sc,parent+'_inner_frame',q,T,parent,group))
  stages[str(stage)]=save(sc,rows,f'sedan_{region}_s{stage}')
 regions[region]={'extends_ART007_region':region,'hide_source_nodes':sorted(extra),'exclude_ART007_nodes':[n for n in meta if n.endswith('_window')],'stages':stages}
# roof/cabin local deformation: roof only, glass and doors independent, preserve all canonical pivots
roofst={}
for stage,amount in [(0,0),(3,.10),(4,.23),(5,.39)]:
 sc=trimesh.Scene(base_frame='asset_root');T,q=entry(src,'roof')
 def roof(w):
  v=w.copy();x,y,z=w.T;v[:,1]-=amount*(.55+.45*np.cos(x*2.5)*np.cos((z+.2)*2));v[:,0]+=amount*.25*np.sin(z*4);return v
 rows=[add(sc,'roof',deform(q,T,roof,2) if stage else q.copy(),T,'asset_root','roof')];roofst[str(stage)]=save(sc,rows,f'sedan_roof_s{stage}')
regions['roof']={'hide_source_nodes':['roof'],'stages':roofst};groups['roof']=['roof']
# Glass mesh surface: project original outer plane to two dimensions, triangulate fan with jagged inner aperture.
# Cracks are actual thin triangle ribbons; shattered state has open hole, retained perimeter shards.
glassmap={}
for key,n in glass_sources.items():
 T,q=entry(src,n);parent=n.rsplit('_',1)[0] if n.startswith('door_') else 'asset_root';v=q.vertices; c=v.mean(0);_,_,V=np.linalg.svd(v-c,full_matrices=False); uv=(v-c)@V[:2].T; hull=ConvexHull(uv);outer=uv[hull.vertices]; center=outer.mean(0); normal=V[2];normal*=1 if (normal@np.array([1 if '_L' in key else -1 if '_R' in key else 0,.4,1 if key=='windshield' else -1 if key=='rear_window' else 0]))>=0 else -1
 # edge midpoints for irregular triangulated perimeter
 ring=np.array([p for a,b in zip(outer,np.roll(outer,-1,axis=0)) for p in (a,(a+b)*.5)]); N=len(ring); inner=center+(ring-center)*np.array([.58+.18*math.sin(i*4.1) for i in range(N)])[:,None];lift=lambda u: c+u@V[:2]+normal*(max((v-c)@normal)+.008)
 stages={}
 for g in range(3):
  sc=trimesh.Scene(base_frame='asset_root');rows=[]
  if g<2:rows.append(add(sc,n,q.copy(),T,parent,key))
  if g==1:
   vv=[];ff=[]
   for i,p in enumerate(ring):
    pts=np.array([center,center+(p-center)*.55+np.array([.025*math.sin(i),.015]),p]);
    for a,b in zip(pts,pts[1:]):
     d=b-a;w=np.array([-d[1],d[0]])/max(np.linalg.norm(d),1e-8)*.006;k=len(vv);vv.extend(lift(np.array([a-w,a+w,b+w,b-w])));ff.extend([[k,k+1,k+2],[k,k+2,k+3]])
   rows.append(add(sc,n+'_cracks',mesh(vv,ff,crack),T,parent,key))
  if g==2:
   vv=lift(np.vstack([ring,inner]));ff=[]
   for i in range(N):j=(i+1)%N;ff.extend([[i,j,N+i],[j,N+j,N+i]])
   rows.append(add(sc,n+'_shards',mesh(vv,ff,glass),T,parent,key))
  stages[str(g)]=save(sc,rows,f'{key}_g{g}')
 groups[key]=[n,n+'_cracks',n+'_shards'];glassmap[key]={'hide_source_nodes':[n],'stages':stages,'parent':parent,'door_group':n.split('_pivot')[0] if n.startswith('door_') else None}
# Wheels, per corner; visual wheel tilt and collapsed tire, source wheel pivots unchanged.
wheelmap={}
for key,ns in wheel_sources.items():
 parent=key+'_pivot';P=src.graph.get(parent)[0];stages={}
 for w in (0,1,2):
  sc=trimesh.Scene(base_frame='asset_root');rows=[];ang=[0,.22,.52][w]*(1 if key.endswith('L') else -1); rot=trimesh.transformations.rotation_matrix(ang,[0,0,1]);
  for n in sorted(ns):
   T,q=entry(src,n);local=np.linalg.inv(P)@T;v=trimesh.transform_points(q.vertices,local)
   if w:
    if n.endswith('_tire'):
     v[:,1]=np.maximum(v[:,1],[-.33,-.24,-.14][w]);v[:,2]*=[1,.93,.78][w];v[:,0]*=[1,1.12,1.30][w]
    v=trimesh.transform_points(v,rot)
   rows.append(add(sc,n,mesh(v,q.faces,q.visual.material),P,parent,key))
  stages[str(w)]=save(sc,rows,f'{key}_w{w}')
 wheelmap[key]={'hide_source_nodes':sorted(ns),'stages':stages,'parent':parent}
# no duplicated panel/respawn guidance, mapping version distinct
pack={'request_id':'ART-008','version':'0.3','status':'delivered_offline_pending_integration','source':old['source'],'ART007_map_sha256':sha(oldp),'preserved_source_pivots':old['preserved_source_pivots'],'regions':regions,'glass':glassmap,'wheels':wheelmap,'detachment_groups':groups,'mass_hints_qualitative':{'doors':'medium','hood/trunk':'medium','bumper':'medium','lamp/mirror':'light','wheel':'heavy','glass':'very_light','roof':'heavy'},'stage_semantics':{'3':'deep progressive crush','4':'severe crush','5':'terminal visual wreck, independent of mechanical state'},'assembly':['Initialize ART007 modules once; replace region S0-S2 with S3-S5 only when confirmed. At S3+ hide additional listed fenders; never instantiate both stages. For side modules omit *_window at ALL ART007 and ART008 stages; glass is a separate layer. Replace source roof, windshield/rear_window and wheel meshes with chosen independent module; keep canonical pivots and sockets.','All GLB mesh nodes contain rest vehicle transforms; reparent using local matrices only, do not retain duplicate root. Door group includes independent side glass component; detaching door removes door glass too. Maintain a persistent detached-ID set, including descendants, across swaps; only explicit reset clears. Each fracture/detach event edge emitted once per component and encounter.','No thresholds or mechanical failure authority. Engine uses genuine separated impact episodes and actual component states; terminal visual is not proof of zero propulsion. Collision proxies are visual debris hints only, never occupancy authority. Roof/glass overlap may require runtime adjustment.'],'provenance':'Original project ART002/007 derived meshes and authored stylized folds, no external assets; project commercial redistribution.'}
(A/'sedan_wreckage_map.json').write_text(json.dumps(pack,indent=2)+'\n')
# Independent reimport checks of every payload and local node transform; report exact metrics.
checks=[]
def ck(x,name):checks.append({'check':name,'pass':bool(x)})
for cat in ['regions','glass','wheels']:
 for k,r in pack[cat].items():
  for stage,rec in r['stages'].items():
   p=O/rec['path'];s=trimesh.load(p,force='scene',process=False);ck(sha(p)==rec['sha256'],p.name+' hash');ck(set(s.graph.nodes_geometry)=={x['node'] for x in rec['nodes']},p.name+' nodes');ck(np.isfinite(s.bounds).all(),p.name+' finite');ck(np.allclose(s.bounds,rec['bounds_m'],atol=1e-5),p.name+' bounds');
   for row in rec['nodes']:
    T,m=entry(s,row['node']);P=src.graph.get(row['attach_parent'])[0] if row['attach_parent']!='asset_root' else np.eye(4);ck(np.allclose(T,P@np.array(row['rest_node_local_matrix_row_major']),atol=1e-6),p.name+' '+row['node']+' matrix');ck(len(m.faces)==row['triangles'] and np.isfinite(m.vertices).all(),p.name+' '+row['node']+' geometry')
ck(all(x['pass'] for x in checks),'all payload checks');report={'passed':sum(x['pass'] for x in checks),'total':len(checks),'checks':checks,'stage_bounds':{k:{s:r['bounds_m'] for s,r in v['stages'].items()} for k,v in regions.items()},'limits':'Offline independent importer, not runtime physics, collider authority, frame rate or creative approval.'};(E/'validation.json').write_text(json.dumps(report,indent=2));print(report['passed'],report['total']);assert report['passed']==report['total']
