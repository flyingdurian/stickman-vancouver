"""ART-007 readable original injury marks and existing Puff Paddle art. Usage: python build_injury_tool.py ART001_004_005_REPO ART006_REPO OUTPUT_REPO."""
import sys,json,struct,hashlib,math,copy
from pathlib import Path
import numpy as np,trimesh
from trimesh.visual.material import PBRMaterial
D=Path(sys.argv[1]); D6=Path(sys.argv[2]); O=Path(sys.argv[3]); A=O/'assets/art'; F=A/'characters/injury/ART-007'; T=A/'characters/equipment/ART-007'; F.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=D/'assets/art/characters/stickman_base.glb';assert sha(base)=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31'
b=base.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);buf=b[28+n:];names=[g['nodes'][i]['name'] for i in g['skins'][0]['joints']]; old=json.loads((D/'assets/art/characters/motion/ART-005_motion.json').read_text()); r=old['source_rig']; rest=np.array(r['rest_local_translation_m']);rw=rest.copy()
for i,p in enumerate(r['parents']):
 if p>=0:rw[i]+=rw[p]
def read(k):
 a=g['accessors'][k];v=g['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(buf,dtype=dt,count=a['count']*c,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
tri={name:[] for name in names}
for p in g['meshes'][0]['primitives']:
 a=p['attributes'];v=read(a['POSITION']).astype(float);ix=read(a['JOINTS_0'])[:,0].astype(int);v-=rw[ix];f=read(p['indices']).reshape(-1,3)
 for i,name in enumerate(names):
  if np.any((ix[f]==i).all(1)):tri[name].extend(v[f[(ix[f]==i).all(1)]])
tri={k:np.array(v) for k,v in tri.items()}
def material(name,rgba):return PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0,roughnessFactor=.8)
plum=material('injury_deep_plum',[89,43,81,255]); gold=material('injury_warm_scuff',[244,176,104,255]); dark=material('injury_ink',[53,34,57,255]); pale=material('injury_pale_scuff',[247,196,125,255])
def mkm(v,f,mat):m=trimesh.Trimesh(vertices=v,faces=f,process=False);m.visual=trimesh.visual.TextureVisuals(material=mat);return m
# Clip original surface triangles to broad axial bands, then offset radially by 3-5 mm.
# This preserves actual underlying silhouette, wraps all azimuths, and avoids a floating ring.
def clip_poly(poly,axis,offset,bound,keepgreater):
 out=[]
 for i,a in enumerate(poly):
  b=poly[(i+1)%len(poly)]; aa=float((a-offset)@axis-bound);bb=float((b-offset)@axis-bound);ina=aa>=-1e-10 if keepgreater else aa<=1e-10;inb=bb>=-1e-10 if keepgreater else bb<=1e-10
  if ina:out.append(a)
  if ina!=inb:out.append(a+(b-a)*(aa/(aa-bb)))
 return np.array(out)
def band(j,axis,lo,hi,gap,mat):
 axis=np.array(axis,float);axis/=np.linalg.norm(axis);o=np.zeros(3);v=[];f=[]
 for t in tri[j]:
  p=clip_poly(t,axis,o,lo,True)
  if len(p)<3:continue
  p=clip_poly(p,axis,o,hi,False)
  if len(p)<3:continue
  # radial expansion around bone long axis; preserve triangle ordering.
  rad=p-np.outer(p@axis,axis);p=p+gap*rad/np.maximum(np.linalg.norm(rad,axis=1,keepdims=True),1e-8);start=len(v);v.extend(p.tolist());f.extend([[start,start+i,start+i+1] for i in range(1,len(p)-1)])
 m=mkm(v,f,mat);keep=m.area_faces>1e-11;m.update_faces(keep);m.remove_unreferenced_vertices();return m
# Chest, forearm and shin surface marks. Region ID mapping is unchanged; new art ID/version path only.
regions={}
def save(n,meshes,j):
 sc=trimesh.Scene(base_frame='attachment_root')
 for node,m in meshes:sc.add_geometry(m,node_name=node,geom_name=node)
 p=F/(n+'.glb');p.write_bytes(sc.export(file_type='glb'));return {'asset':str(p.relative_to(O)),'joint':j,'translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'scale':[1,1,1],'inherit_uniform_actor_scale':True,'nodes_low_to_high':[x[0] for x in meshes],'sha256':sha(p),'bounds_m':sc.bounds.tolist(),'triangles':sum(len(m.faces) for _,m in meshes)}
for region,j,axis,lo,hi in [('torso','chest',[0,1,0],-.064,.065),('arm_L','forearm_L',rest[names.index('hand_L')],.045,.19),('arm_R','forearm_R',rest[names.index('hand_R')],.045,.19),('leg_L','shin_L',rest[names.index('foot_L')],.09,.265),('leg_R','shin_R',rest[names.index('foot_R')],.09,.265)]:
 span=hi-lo;primary=band(j,axis,lo,hi,.0035,plum);accent=band(j,axis,lo+span*.18,lo+span*.38,.0055,gold);line=band(j,axis,lo+span*.73,lo+span*.83,.0055,dark)
 regions[region]=save('readable_'+region,[('injury_primary',primary),('injury_accent',accent),('injury_deep_edge',line)],j)
# Head decals: sample the exact front surface of source head and all expression covers. Broaden cheeks without obscuring the expression eyes/mouth.
def frontz(tr,xy):
 a=tr[:,0,:2];d=tr[:,1,:2]-a;e=tr[:,2,:2]-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0];ok=abs(det)>1e-12;a=a[ok];d=d[ok];e=e[ok];det=det[ok];tr=tr[ok];w=xy-a;u=(w[:,0]*e[:,1]-w[:,1]*e[:,0])/det;v=(d[:,0]*w[:,1]-d[:,1]*w[:,0])/det;mask=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8);z=tr[:,0,2]+u*(tr[:,1,2]-tr[:,0,2])+v*(tr[:,2,2]-tr[:,0,2]);return float(z[mask].max()) if mask.any() else -1
head=tri['head'];covers=[]
for f in sorted((D/'assets/art/characters/expressions').glob('*.glb')):
 sc=trimesh.load(f,force='scene',process=False);tf,gn=sc.graph.get('face_cover');m=sc.geometry[gn];covers.append(trimesh.transform_points(m.vertices,tf)[m.faces]);assert len(covers)<=6
assert len(covers)==6

def oval(cx,cy,rx,ry,angle,surf,mat,offset=.004):
 # triangulated rings; sample the actual faceted source surface
 xy=[[cx,cy]];faces=[];N=32;levels=5
 for r in range(1,levels+1):
  for i in range(N):
   a=2*math.pi*i/N;x=rx*r/levels*math.cos(a);y=ry*r/levels*math.sin(a);xy.append([cx+x*math.cos(angle)-y*math.sin(angle),cy+x*math.sin(angle)+y*math.cos(angle)])
 for i in range(N):faces.append([0,1+i,1+(i+1)%N])
 for r in range(1,levels):
  j=1+(r-1)*N;k=j+N
  for i in range(N):ni=(i+1)%N;faces.extend([[j+i,k+i,k+ni],[j+i,k+ni,j+ni]])
 z=[frontz(surf,np.array(q)) for q in xy];assert min(z)>0
 return mkm([[*q,h+offset] for q,h in zip(xy,z)],faces,mat)
for name,surf in [('readable_head',head),('readable_head_expression',np.concatenate([head,*covers]))]:
 bruise=oval(.137,-.056,.060,.037,-.45,surf,plum,.006);scuff=oval(-.135,-.078,.057,.018,.56,surf,gold,.006);edge=oval(.147,-.059,.033,.010,-.45,surf,dark,.009)
 data=save(name,[('injury_primary',bruise),('injury_accent',scuff),('injury_deep_edge',edge)],'head')
 if name=='readable_head':regions['head']=data
 else:regions['head']['expression_cover_asset']=data['asset'];regions['head']['expression_cover_sha256']=data['sha256'];regions['head']['expression_cover_triangles']=data['triangles']
oldmap=D6/'assets/art/characters/injury/ART-006_injury_map.json';prior=json.loads(oldmap.read_text());assert set(prior['regions'])==set(regions)
pack={'request_id':'ART-007C','version':'0.3','id_status':'proposed optional replacement visual mapping; GP002 region IDs unchanged','source_rig_sha256':sha(base),'source_ART006_map_sha256':sha(oldmap),'units':'metres','space':'bone local','regions':regions,'level_visibility':{'0':{'nodes':0},'1':{'nodes':1},'2':{'nodes':2},'3':{'nodes':3}},'aggregate_queries':prior['aggregate_queries'],'limp_clip_by_confirmed_side':prior['limp_clip_by_confirmed_side'],'gear_detachment':prior['gear_detachment'],'binding':['Use ART-006 or ART-007 marks per actor, not both. Choose expression-cover head asset when cover is present.','Use one region attachment and activate named nodes in listed order. Clear on confirmed injury reset; no thresholds, damage or inventory mutation.','Broad non-gory plum and warm scuffs wrap limb surface, intentionally exaggerated; visible from multiple azimuths. Gear can occlude naturally. No optional blood mesh; retain ART-006 bleed setting off by default.'],'provenance':'Original stylized marks derived from own ART-001/004 geometry; commercial project use.'}
(F/'ART-007_injury_map.json').write_text(json.dumps(pack,indent=2)+'\n')
# Existing gp.tool.puff: original oversized cushioned oval face, blue handle, contrasting rim.
# hand-local +Z length, pad front +Z. No weapon performance or physical effect encoded.
sc=trimesh.Scene(base_frame='attachment_root')
def pm(name,rgba,rough=.6):return PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0,roughnessFactor=rough)
def add(n,m,material,center):m.visual=trimesh.visual.TextureVisuals(material=material);tf=np.eye(4);tf[:3,3]=center;sc.add_geometry(m,node_name=n,geom_name=n,transform=tf)
handle=trimesh.creation.cylinder(radius=.041,height=.32,sections=16);add('paddle_grip',handle,pm('puff_grip',[41,70,79,255]),[0,0,.125]);
for k in range(3):add('grip_band_'+str(k),trimesh.creation.cylinder(radius=.045,height=.018,sections=16),pm('puff_grip_band',[99,180,184,255]),[0,0,.035+.062*k]);
def ellipsoid(ext):m=trimesh.creation.icosphere(subdivisions=2,radius=1);m.apply_scale(ext);return m
add('paddle_shell',ellipsoid([.235,.175,.071]),pm('puff_shell',[33,111,124,255]),[0,0,.375]);add('paddle_cushion',ellipsoid([.211,.153,.062]),pm('puff_cushion',[70,211,211,255]),[0,0,.410]);add('paddle_emblem',ellipsoid([.063,.043,.016]),pm('puff_emblem',[245,221,128,255]),[0,.015,.469]);p=T/'puff_paddle.glb';p.write_bytes(sc.export(file_type='glb'));tool={'request_id':'ART-007D','version':'0.3','id_status':'proposed visual mapping for existing confirmed GP001 ID','catalog_id':'gp.tool.puff','visual_ref':'toybox.puff','path':str(p.relative_to(O)),'sha256':sha(p),'source_rig_sha256':sha(base),'attachment':{'joint':'hand_R','translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'scale':[1,1,1],'inherit_uniform_actor_scale':True},'bounds_m':sc.bounds.tolist(),'sweep_reference':{'joint':'hand_R','center_joint_local_m':[0,0,.41],'tip_joint_local_m':[0,.015,.485],'shape_hint':'ellipsoid broad visual pad, local radii [0.235,0.175,0.071]; lead owns actual shape, swept samples and confirmed contact'},'provenance':'Original fictional padded toy, no external or licensed weapon assets; commercial project use.','binding':'Use existing GP001 tool ID. Remove placeholder when equipped; use right-hand compatible ART-005 clip and actual paddle center/shape instead of nominal .27m tip. No new item, stats, price or damage logic.'};(T/'puff_paddle.delivery.json').write_text(json.dumps(tool,indent=2)+'\n')
print('regions',[(k,v['triangles']) for k,v in regions.items()]); print('paddle bounds',sc.bounds)
