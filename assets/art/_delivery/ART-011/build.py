"""ART-011 original modular local sandbox destruction. Run prior_repo output_repo. No real-world structural or vehicle dynamics simulation."""
import sys,json,math,hashlib,copy
from pathlib import Path
import numpy as np,trimesh as tm
from trimesh.visual.material import PBRMaterial
D=Path(sys.argv[1]);O=Path(sys.argv[2]);A=O/'assets/art/world/destruction/ART-011';V=O/'assets/art/vehicles/damage/ART-011';C=O/'assets/art/characters/injury/ART-011';A.mkdir(parents=True,exist_ok=True);V.mkdir(parents=True,exist_ok=True);C.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sedan=D/'assets/art/vehicles/sedan.glb';oldmap=D/'assets/art/vehicles/damage/ART-008/sedan_wreckage_map.json';old=json.loads(oldmap.read_text());assert sha(sedan)=='043151a08fb339fed528e4817e884f03172ec411d5e9887ef02ab51095cd58a0';assert sha(oldmap)=='780ecae1f16739e820d2be3fd135327be7f9d5781b977da4a4772c3e5513ffb4';src=tm.load(sedan,force='scene',process=False)
palette={'plaster':'#B8A995','brick':'#A66D57','brick_light':'#C18A6B','core':'#615B58','floor':'#848D90','floor_alt':'#929C9D','floor_edge':'#536168','aggregate':'#666D70','metal':'#A6B5B5','dark':'#394B53','rust':'#A2694A','scrape':'#D9C39D','darkrubber':'#30353D','injury':'#90496B','warm':'#DCAC6D'}
def material(k):h=palette[k];return PBRMaterial(name=k,baseColorFactor=[int(h[i:i+2],16)/255 for i in (1,3,5)]+[1],metallicFactor=.38 if k in ['metal','dark','scrape'] else 0,roughnessFactor=.8)
def add(sc,n,m,k,T=None):m.visual=tm.visual.TextureVisuals(material=material(k));sc.add_geometry(m,node_name=n,geom_name=n,transform=np.eye(4) if T is None else T);return m
# bounded convex partition, every polygon is original art, not structural analysis
# bisector half-plane clipping

def clip(poly,n,b):
 out=[]
 for a,c in zip(poly,np.roll(poly,-1,axis=0)):
  f=a@n-b;g=c@n-b;inside=f<=1e-10
  if inside:out.append(a)
  if inside!=(g<=1e-10):out.append(a+(c-a)*f/(f-g))
 return np.array(out)
def cells(w,h,seeds):
 rect=np.array([[-w/2,0],[w/2,0],[w/2,h],[-w/2,h]],float);ret=[]
 for i,s in enumerate(seeds):
  poly=rect.copy()
  for j,t in enumerate(seeds):
   if i!=j:poly=clip(poly,t-s,(t@t-s@s)/2)
  assert len(poly)>=3;ret.append(poly)
 return ret
def area(p):return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))/2
# independent convex prisms, faces classified by actual node names/materials. Deliberate small gaps and bevels at damaged stage only.
# One geometry per cell, material faces from vertex colors are avoided; each cell gets one palette; bevel is geometry.
def prism(poly,kind,stage,idx,thick):
 center=poly.mean(0);q=poly if stage==0 else center+(poly-center)*(.965 if stage==1 else .935);n=len(q);c=center.copy();
 if kind=='wall':
  zoffset=0 if stage==0 else .03*stage*math.sin(idx*2.8);bump=0 if stage==0 else .05*stage*math.exp(-((c[0]/.66)**2+((c[1]-.95)/.65)**2));front=thick/2+zoffset-bump;back=-thick/2+zoffset;front=max(front,back+.045)
  v=np.vstack([np.c_[q,np.full(n,back)],np.c_[q,np.full(n,front)]])
 else:
  # x,z plane, top y=0 intact, compressed bowl in damaged cells. All fragments are still convex wedges.
  z=q[:,1]-.9;rad=np.sqrt(q[:,0]**2+z*z);depth=0 if stage==0 else (.11 if stage==1 else .19)*np.exp(-(rad/.68)**2);y=-np.array(depth if stage else np.zeros(n));v=np.vstack([np.c_[q[:,0],np.full(n,-thick),z],np.c_[q[:,0],y,z]])
 # convex hull produces valid physics-proxy candidate; source cells have exact intact coverage
 m=tm.convex.convex_hull(v);return m
wallseeds=np.array([[-.83,.30],[-.22,.22],[.42,.28],[.92,.45],[-.82,.91],[-.19,.82],[.32,1.06],[.86,1.16],[-.73,1.63],[-.12,1.64],[.55,1.66]])
floorseeds=np.array([[-.66,.22],[-.07,.18],[.63,.20],[-.58,.85],[.0,.84],[.59,.86],[-.60,1.48],[.03,1.50],[.64,1.50]])
modulemap={}
for name,kind,w,h,thick,seeds in [('wall_panel','wall',2.4,1.95,.24,wallseeds),('floor_tile','floor',1.8,1.8,.22,floorseeds)]:
 polys=cells(w,h,seeds);rec={'family_id':'yard07.'+name,'dimensions_m':[w,h,thick] if kind=='wall' else [w,thick,h],'origin':'ground centre, Y up +Z forward' if kind=='wall' else 'walking surface centre at y=0, tile extends below','footprint_cells':[{ 'fragment_id':f'{name}.f{i:02d}','polygon_xy_or_xz':p.tolist(),'area_m2':area(p)} for i,p in enumerate(polys)],'states':{}};assert abs(sum(area(p) for p in polys)-w*h)<1e-8
 for stage,label in enumerate(['intact','damaged','fractured']):
  sc=tm.Scene(base_frame='asset_root');rows=[]
  for i,p in enumerate(polys):
   m=prism(p,kind,stage,i,thick);center=m.bounds.mean(0);m.apply_translation(-center);T=tm.transformations.translation_matrix(center);node=f'{name}_f{i:02d}';mat='plaster' if kind=='wall' else 'floor';add(sc,node,m,mat,T);bounds=m.bounds.tolist();facing=[]
   if kind=='wall':
    # clipped original brick course relief, one child mesh per palette; moves/detaches with its cell. Never a collider.
    q=p if stage==0 else p.mean(0)+(p-p.mean(0))*(.965 if stage==1 else .935);zface=float(center[2]+m.bounds[1,2]);meshes_by_mat={'brick':[],'brick_light':[]}
    for course in range(10):
     y0=course*.195+.012;y1=(course+1)*.195-.012
     for col in range(-4,5):
      x0=col*.40+.20*(course%2)-.19;x1=x0+.38;poly=q.copy()
      for nn,bb in [(np.array([1.,0]),x1),(np.array([-1.,0]),-x0),(np.array([0.,1]),y1),(np.array([0.,-1]),-y0)]:
       if len(poly)<3:break
       poly=clip(poly,nn,bb)
      if len(poly)<3 or area(poly)<1e-5:continue
      z0=zface+.001;z1=zface+.009 if stage<2 else zface+.012;vv=np.vstack([np.c_[poly,np.full(len(poly),z0)],np.c_[poly,np.full(len(poly),z1)]])-center;mm=tm.convex.convex_hull(vv);meshes_by_mat['brick_light' if (course+col)%5==0 else 'brick'].append(mm)
    for mk,ms in meshes_by_mat.items():
     if ms:
      vn=node+'_facing_'+mk;add(sc,vn,tm.util.concatenate(ms),mk,T);facing.append(vn)
   rows.append({'fragment_id':f'{name}.f{i:02d}','node':node,'visual_children':facing,'parent':'asset_root','translation_m':center.tolist(),'rotation_xyzw':[0,0,0,1],'bounds_local_m':bounds,'proxy':{'shape':'convex_hull','points_local_m':m.vertices.tolist()},'mass_weight_fraction':area(p)/(w*h),'mass_class_hint':'light' if kind=='wall' else 'medium','eligible_detach':True if kind=='wall' else i in (1,3,4,5,7),'material_family':'fictional masonry' if kind=='wall' else 'fictional pavement'})
  f=A/(name+'_'+label+'.glb');f.write_bytes(sc.export(file_type='glb'));rec['states'][label]={'path':str(f.relative_to(O)),'sha256':sha(f),'nodes':rows,'triangles':sum(len(m.faces) for m in sc.geometry.values())}
 rec['binding']='One scene per cell instance, stable fragment IDs at all stages. For weak wall use preexisting constrained dynamic fragments; actual contact drives release. Move every visual_children node with its owning fragment, no collider on facing. Do not spawn a second intact visual or replace detached bodies on swaps. Keep static reinforced comparison separate.' if kind=='wall' else 'Local modular floor visual and convex chunks. Top remains navigable via lead-owned safe support/collision policy. On actual eligible fracture edge release only centre fragments marked eligible; no blanket floor removal or unsupported falling actor. Persist removed IDs until reset. Do not double-spawn rubble.'
 rec['mass_guidance']='Normalized area weights sum to 1; suggested light toybox masonry module 18–32 kg total OR floor loose chunk group 8–20 kg total as fictional arcade test range, not real material density; SIM/lead own actual mass and constraint/energy thresholds.';modulemap[name]=rec
# Exposed hub/scrape modules, attached to exact existing asset_root and driven by confirmed detached wheel state, not fake traction.
# Source pivots are authoritative; do not use wheel spin pivot for stationary suspension. No colliders that could create ghost traction.
vehicle=[]
def v_save(sc,name,binding,extra):
 p=V/(name+'.glb');p.write_bytes(sc.export(file_type='glb'));r=tm.load(p,force='scene',process=False);vehicle.append(dict(path=str(p.relative_to(O)),sha256=sha(p),bounds_m=r.bounds.tolist(),nodes=sorted(r.graph.nodes_geometry),binding=binding,**extra))
for k in sorted(old['wheels']):
 pivot=k+'_pivot';P=src.graph.get(pivot)[0];p=P[:3,3];sgn=1 if k.endswith('L') else -1;sc=tm.Scene(base_frame='asset_root');axis=tm.geometry.align_vectors([0,0,1],[sgn,0,0]);
 # axle-facing brake-like fictional exposed rotor, central hub and bent support shoe. Decorative only.
 def cyl(n,at,r,h,kmat):m=tm.creation.cylinder(radius=r,height=h,sections=16);add(sc,n,m,kmat,tm.transformations.translation_matrix(at)@axis)
 cyl(k+'_exposed_rotor',p+[sgn*.025,0,0],.18,.04,'metal');cyl(k+'_hub_cap',p+[sgn*.058,0,0],.075,.05,'dark');
 for i,a in enumerate(np.linspace(0,2*np.pi,6)[:-1]):cyl(k+'_bolt_'+str(i),p+[sgn*.067,.11*math.cos(a),.11*math.sin(a)],.014,.022,'rust')
 # local skid marker positioned above ground at normal rest; actual chassis tilt determines contact.
 at=p+[-sgn*.045,-.195,0];m=tm.creation.box(extents=[.15,.08,.23]);T=tm.transformations.translation_matrix(at)@tm.transformations.rotation_matrix(sgn*.25,[0,0,1]);add(sc,k+'_scrape_shoe',m,'scrape',T);v_save(sc,k+'_missing_support','Show only after confirmed wheel detached; no visual wheel respawn, no collider or traction from decoration. Actual scrape based on physical contact, not visibility.',{'component_id':k,'source_wheel_pivot':pivot,'source_pivot_matrix_row_major':P.tolist(),'attach_parent':'asset_root','scrape_reference_vehicle_local_m':(at+[0,-.04,0]).tolist(),'visibility_condition':'detached_confirmed','collider':'none; decorative. Source chassis/lead contact authority unchanged'})
# Deeper exposed bay replacements for S5, replace only old ART008 ribs/rails, not hood/bumper/mounts.
for region in ['front','rear']:
 stage=old['regions'][region]['stages']['5'];p=D/stage['path'];assert sha(p)==stage['sha256'];sc0=tm.load(p,force='scene',process=False);sc=tm.Scene(base_frame='asset_root');replaced=[x['node'] for x in stage['nodes'] if '_exposed_rail_' in x['node'] or '_bay_rib_' in x['node']];assert len(replaced)==6
 for i,n in enumerate(replaced):
  T,key=sc0.graph.get(n);m=sc0.geometry[key].copy();m.apply_transform(T);v=m.vertices.copy();mid=v.mean(0);v[:,1]+=.065*np.sin((v[:,2]-mid[2])*19+i*1.7);v[:,2]+=(1 if region=='rear' else -1)*(.04+.035*math.sin(i*2.4));v[:,0]+=.035*np.sin(v[:,1]*13+i);m.vertices=v;m.fix_normals();add(sc,n+'_ART011_folded',m,'metal' if i%2==0 else 'rust')
 # extra exposed bowed cross-member, inside source S5 bounds; no overlap duplication of old ribs.
 bnd=sc.bounds;mid=bnd.mean(0);pts=np.array([[bnd[0,0],mid[1]-.02,mid[2]],[0,mid[1]+.04,mid[2]+(.045 if region=='front' else -.045)],[bnd[1,0],mid[1]-.03,mid[2]]]);
 for i,(a,b) in enumerate(zip(pts,pts[1:])):
  m=tm.creation.cylinder(radius=.026,height=np.linalg.norm(b-a),sections=8);T=tm.transformations.translation_matrix((a+b)/2)@tm.geometry.align_vectors([0,0,1],b-a);add(sc,region+'_folded_crossbar_'+str(i),m,'scrape',T)
 v_save(sc,region+'_s5_exposed_replacement','Optional S5-only swap for old exposed rails/ribs; show when hood/trunk removed; hide exactly replaced names, no new component or collider. Existing ART008 detach state persists.',{'region_id':region,'minimum_stage':5,'source_stage_sha256':stage['sha256'],'replace_ART008_nodes':replaced,'attach_parent':'asset_root','collider':'none; decorative','visibility_condition':'S5 and hood/trunk detach confirmed'})
# Optional non-gory character injury effects: stylized curved sleeve/shin scuff overlay on existing prototype bone widths.
# No limb separation or additional collider, severity gates are confirmed gameplay values only.
injury=[]
for side in ['L','R']:
 for j,reg,offset,rads in [('forearm_'+side,'arm_'+side,[.075 if side=='L' else -.075,-.11,0],[.057,.073,.055]),('shin_'+side,'leg_'+side,[.003 if side=='L' else -.003,-.17,0],[.064,.088,.061])]:
  sc=tm.Scene(base_frame='attachment_root');# shape around thin segment axis, broken scuff collar has actual mesh, no gore
  for i,(y,r,k) in enumerate([(offset[1]-.025,rads[0],'injury'),(offset[1]+.025,rads[0]+.004,'warm')]):
   m=tm.creation.torus(major_radius=r,minor_radius=.009,major_sections=24,minor_sections=8);T=tm.transformations.translation_matrix([offset[0],y,offset[2]])@tm.geometry.align_vectors([0,0,1],[.43 if side=='L' and reg.startswith('arm') else -.43 if reg.startswith('arm') else 0,-1,0]);add(sc,'severity_band_'+str(i),m,k,T)
  p=C/('kinetic_mark_'+reg+'.glb');p.write_bytes(sc.export(file_type='glb'));injury.append({'region_id':reg,'joint':j,'path':str(p.relative_to(O)),'sha256':sha(p),'bounds_m':sc.bounds.tolist(),'nodes':sorted(sc.graph.nodes_geometry),'translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'gates':'optional stylized damage setting AND confirmed injury level >=2; exclusive alternative to ART007 mark, off by default; show second band at 3. No dismemberment or hit authority.'})
(A/'environment_map.json').write_text(json.dumps({'request_id':'ART-011A','version':'0.3','status':'delivered_offline_pending_runtime','modules':modulemap,'instance_key':'epoch + stable module instance ID + fragment_id; no shared schema edit','states':['intact','damaged','fractured'],'event_gate':'confirmed separated physical contact episode and solver-authorized state edge, not animation or threshold alone; once per fragment detach per epoch','debris_budget_hint':{'max_new_fragments_per_activation':12,'max_transient_dynamic_fragments':24,'persistent_functional_vehicle_parts':'separate from transient budget; lead/SIM policy controls cleanup'},'LOD':'Single low-poly LOD0, instance stable cells; suppress cosmetics before authoritative bodies, lead owns performance','provenance':'Original fictional toybox geometry, commercial project use; no actual structure engineering.'},indent=2)+'\n')
(V/'vehicle_visual_map.json').write_text(json.dumps({'request_id':'ART-011B','version':'0.3','source_sedan_sha256':sha(sedan),'source_ART008_map_sha256':sha(oldmap),'source_preserved_pivots':old['preserved_source_pivots'],'assets':vehicle,'gates':'actual state/confirmed detached component only. No extra traction, damage or positive thrust; preserve terminal zero-thrust; actual scrape/drag physics and audio engine-owned','provenance':'Original optional cosmetics derived from own exact ART002/008 geometry.'},indent=2)+'\n')
(C/'kinetic_marks.json').write_text(json.dumps({'request_id':'ART-011C','version':'0.3','status':'optional non-gory visual only; runtime fit pending','assets':injury,'content_toggle_default':False,'severity_levels':[0,1,2,3],'provenance':'Original stylized art, no gore, no gameplay rules.'},indent=2)+'\n');print('environment',sum(len(v['states']) for v in modulemap.values()),'vehicle',len(vehicle),'injury',len(injury))
