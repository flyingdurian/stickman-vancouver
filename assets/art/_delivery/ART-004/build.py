from pathlib import Path
import json, hashlib, math, zipfile, struct, argparse
import numpy as np
import trimesh as tm
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals
P=argparse.ArgumentParser();P.add_argument('--output',type=Path,required=True);P.add_argument('--art001',type=Path,required=True);P.add_argument('--art002',type=Path,required=True);args=P.parse_args();root=args.output
D=root/'assets/art/_delivery/ART-004';D.mkdir(parents=True,exist_ok=True)
COL={'brick':'#A66F57','brick_alt':'#B47D63','glass':'#82B5BA','frame':'#35444D','trim':'#303B43','face':'#D8C6AA','ink':'#202A32','eye_white':'#F3E8D3','gear_navy':'#405C73','gear_teal':'#497E81','gear_gold':'#D1A85C','gear_dark':'#303B43','gear_light':'#9CB1B6'}
def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
COLORS={k:[linear(int(v[i:i+2],16)/255) for i in (1,3,5)]+[1] for k,v in COL.items()}
sha=lambda b:hashlib.sha256(b).hexdigest()
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
def raw(b):return json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
def box(size):return tm.creation.box(extents=size)
def ellipse(rx,ry,rz):
 m=tm.creation.icosphere(subdivisions=2);m.apply_scale([rx,ry,rz]);return m
def color(m,k):
 m.visual=TextureVisuals(material=PBRMaterial(name=k,baseColorFactor=COLORS[k],roughnessFactor=.85 if k=='face' else .56 if k=='trim' else .82,metallicFactor=.18 if k=='trim' else .06 if k=='gear_light' else 0));return m
class Asset:
 def __init__(self):self.s=tm.Scene(base_frame='asset_root');self.parts={};self.colliders=[];self.sockets=[]
 def add(self,n,m,k,p=(0,0,0)):
  m=color(m,k);p=np.asarray(p,float);self.s.add_geometry(m,node_name=n,geom_name=n,transform=tm.transformations.translation_matrix(p));self.parts[n]={'translation_m':p.tolist(),'rotation_xyzw':[0,0,0,1],'parent':'asset_root','material':k,'local_bounds_m':m.bounds.tolist(),'triangles':len(m.faces)};return m
 def socket(self,n,p,d):
  self.s.graph.update(frame_from='asset_root',frame_to=n,matrix=tm.transformations.translation_matrix(p));self.sockets.append({'node':n,'parent':'asset_root','translation_m':list(p),'rotation_xyzw':[0,0,0,1],'direction_local':list(d)})
 def collider(self,n,center,size):self.colliders.append({'node':n,'shape':'box','center_m':list(center),'size_m':list(size),'rotation_xyzw':[0,0,0,1]})
 def hull(self,n,m):self.colliders.append({'node':n,'shape':'convex','vertices_m':m.convex_hull.vertices.tolist()})
manifest=[]
def save(a,path,id,description,extra={}):
 p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(a.s.export(file_type='glb'));m={'request_id':id,'id_status':'proposed for lead approval','version':'0.3','assigned_role':'art','path':path,'description':description,'status':{'delivered':True,'offline_tested':False,'integrated':False,'creative_accepted':False},'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'units':'metre','up_axis':'+Y','forward_axis':'+Z','origin':'ground center' if '/world/' in path else 'attachment-local pivot (not ground asset)','bounds_m':a.s.bounds.tolist(),'triangles':sum(x['triangles'] for x in a.parts.values()),'materials':sorted({x['material'] for x in a.parts.values()}),'node_transforms':a.parts,'sockets':a.sockets,'colliders':a.colliders,'lod_intent':'Single lightweight LOD0; runtime LOD and physics policy lead-owned','compatibility':'glTF 2.0 / contract v0.3; art-side proposal only','provenance':'Original procedural geometry for STICKMAN: VANCOUVER; no third-party geometry, images, logos or textures. Intended for project use and commercial redistribution subject to owner rights.','known_limitations':['Offline only; no production engine import, performance or creative acceptance.'],**extra};write(p.with_suffix('.delivery.json'),m);manifest.append(m);return m
# Polygonal toy chunks, not structural/demolition simulation. Convex prisms with shared borders.
def prism(poly,depth):
 p=np.array(poly,float);c=p.mean(axis=0);p=p-c;n=len(p);v=np.vstack([np.c_[p,np.full(n,-depth/2)],np.c_[p,np.full(n,depth/2)]]);f=[]
 for i in range(1,n-1):f.extend([[0,i+1,i],[n,n+i,n+i+1]])
 for i in range(n):j=(i+1)%n;f.extend([[i,j,n+j],[i,n+j,n+i]])
 m=tm.Trimesh(vertices=v,faces=f,process=True);m.fix_normals();assert m.is_watertight and m.is_convex;return m,[*c,0.]
W='assets/art/world/destruction/';F='assets/art/characters/expressions/';G='assets/art/characters/equipment/';V='assets/art/vehicles/damage/'
# 3 x 2 wall, six irregular convex toy pieces with a shared boundary.
# Triangulate each of two rectangles around an off-center vertex (four per rectangle).
wall=[]
for x0,x1,c in [(-1.5,0,(-.66,.88)),(0,1.5,(.79,1.12))]:
 corners=[(x0,0),(x1,0),(x1,2),(x0,2)]
 for i in range(4):wall.append([corners[i],corners[(i+1)%4],c])
# Window glass square with four angular reusable pieces; frame remains anchored.
window=[];corners=[(-.65,.12),(.65,.12),(.65,1.42),(-.65,1.42)];c=(.13,.79)
for i in range(4):window.append([corners[i],corners[(i+1)%4],c])
def module(name,polys,depth,frame=False):
 intact=Asset();fract=Asset();pieces=[];merged=[]
 for i,poly in enumerate(polys):
  n=f'fragment_{i+1:02}';m,p=prism(poly,depth);k='glass' if frame else ('brick' if i%3 else 'brick_alt');fract.add(n,m.copy(),k,p);fract.hull(n,m);merged.append((m.copy().apply_translation(p),k));pieces.append({'node':n,'translation_m':p,'rotation_xyzw':[0,0,0,1],'bounds_local_m':m.bounds.tolist(),'collider_node':n})
 for k in sorted(set(k for m,k in merged)):intact.add('intact_'+k,tm.util.concatenate([m for m,kk in merged if kk==k]),k)
 if frame:
  for a in [intact,fract]:
   for n,size,p in [('frame_bottom',(1.5,.12,.14),(0,.06,0)),('frame_top',(1.5,.12,.14),(0,1.48,0)),('frame_left',(.10,1.30,.14),(-.70,.77,0)),('frame_right',(.10,1.30,.14),(.70,.77,0))]:a.add(n,box(size),'frame',p);a.collider(n,[0,0,0],size)
  intact.collider('intact_glass',[0,.77,0],[1.3,1.3,depth]);retained=['frame_bottom','frame_top','frame_left','frame_right']
 else:intact.collider('asset_root',[0,1,0],[3,2,depth]);retained=[]
 for a in [intact,fract]:a.socket('module_anchor',[0,0,0],[0,0,1])
 p1=W+name+'_intact.glb';p2=W+name+'_fragments.glb';pair={'intact_path':p1,'fragment_path':p2,'fragments':pieces,'retained_static_nodes':retained,'states':{'intact':{'asset':p1},'damaged':{'asset':p2,'hidden_or_detached_nodes':['fragment_01'],'retain_other_fragments':True},'fractured':{'asset':p2,'detach_nodes':[p['node'] for p in pieces]},'reset':{'asset':p1,'remove_all_spawned_fragments':True}},'note':'Fictional decorative non-load-bearing toy module; authored chunk swaps only; no structural simulation, fracture forces or thresholds. Lead owns pooling, reset, masses and activation.'}
 save(intact,p1,'ART-004A' if not frame else 'ART-004B',name+' intact',{'pairing':pair,'facade_category':'generic fictional low-rise masonry infill' if not frame else 'generic fictional window insert','known_limitations':['Opaque stylized glass if applicable; seams authored, no dynamic fracture; runtime not tested.']});save(fract,p2,'ART-004A-fragments' if not frame else 'ART-004B-fragments',name+' fracture assembly',{'pairing':pair,'facade_category':'generic fictional low-rise masonry infill' if not frame else 'generic fictional window insert','known_limitations':['Reusable pivot-local convex toy chunks; no automatic fracture or dynamic simulation; runtime not tested.']})
module('toy_wall',wall,.24);module('toy_window',window,.035,True)
# Existing source assets: preserve exact bytes, node names and per-vehicle fit.
with zipfile.ZipFile(args.art001) as z:
 rig_path='assets/art/characters/stickman_base.glb';rig_b=z.read(rig_path);rig=json.loads(z.read('assets/art/characters/stickman_base.rig.json'));rig_hash=sha(rig_b)
assert rig_hash=='1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31'
rigref={'path':rig_path,'sha256':rig_hash,'source_pr':4,'source_commit':'74e5200beb6c5e73ab0badddc733eefb21b7fdf1'};joint={j['name']:j for j in rig['joint_transforms']};assert len(joint)==18
fleet={};widths={}
with zipfile.ZipFile(args.art002) as z:
 for name in ['sedan','hatchback','police_cruiser']:
  path='assets/art/vehicles/'+name+'.glb';b=z.read(path);meta=json.loads(z.read(path.replace('.glb','.delivery.json')));assert sha(b)==meta['sha256'];sc=tm.load_scene(file_obj=__import__('io').BytesIO(b),file_type='glb',process=False);T,geom=sc.graph.get('front_bumper');m=sc.geometry[geom];size=m.extents;assert np.allclose(T[:3,:3],np.eye(3));fleet[name]={'path':path,'sha256':sha(b),'source_node':'front_bumper','parent':'asset_root','translation_m':T[:3,3].tolist(),'rotation_xyzw':[0,0,0,1],'original_bounds_local_m':m.bounds.tolist(),'scale':(size/np.array([1.53,.12,.12])).tolist(),'hide_source_node_only_while_fixture_active':True};widths[name]=size.tolist()
a=Asset();a.add('detachable_bumper',box([1.53,.12,.12]),'trim');a.collider('detachable_bumper',[0,0,0],[1.53,.12,.12]);a.socket('bumper_mount',[0,0,0],[0,0,1]);save(a,V+'front_bumper_fixture.glb','ART-004C','Removable front bumper replacement, nominal sedan local origin',{'fleet':fleet,'source_pr':16,'source_commit':'2b6cee4da1f1ebefa9fecd57d52901e5fc66eb09','states':{'intact':'original front_bumper visible; fixture absent','damaged':'hide original front_bumper, show attached fixture; optional visual offset lead-owned','fractured':'detach fixture preserving world transform, original hidden','reset':'remove fixture and restore original front_bumper'},'known_limitations':['Bumper-only appearance swap; underlying chassis proxy unchanged; no damage model, break impulse or deformation. Nonuniform scaling must be baked into detached collider by lead.']})
# Face patch radius .248 encloses original two eye meshes. Curved surface, named separate features.
def surf(x,y,r=.249):
 # Taper the patch into the source head around the perimeter; retain eye-clearance centrally.
 t=np.clip((math.hypot(x,y)-.115)/.063,0,1);rad=r-.018*(t*t*(3-2*t));return math.sqrt(max(0,rad*rad-x*x-y*y))
def disk(cx,cy,rx,ry,r=.254,n=24):
 v=[[cx,cy,surf(cx,cy,r)]]+[[cx+rx*math.cos(2*math.pi*i/n),cy+ry*math.sin(2*math.pi*i/n),surf(cx+rx*math.cos(2*math.pi*i/n),cy+ry*math.sin(2*math.pi*i/n),r)] for i in range(n)];return tm.Trimesh(vertices=v,faces=[[0,1+i,1+(i+1)%n] for i in range(n)],process=False)
def patch():
 n=40;v=[[0,0,.248]];f=[]
 for j in range(1,7):
  rr=.178*j/6
  for i in range(n):x=rr*math.cos(i*2*math.pi/n);y=rr*math.sin(i*2*math.pi/n);v.append([x,y,surf(x,y,.248)])
 for i in range(n):f.append([0,1+i,1+(i+1)%n])
 for j in range(5):
  a=1+j*n;b=a+n
  for i in range(n):k=(i+1)%n;f.extend([[a+i,b+i,b+k],[a+i,b+k,a+k]])
 return tm.Trimesh(vertices=v,faces=f,process=False)
def line(points,w=.009,r=.256):
 # projected rounded strokes from strips, no textures
 v=[];f=[]
 for i,(x,y) in enumerate(points):
  p=np.array(points[min(i+1,len(points)-1)])-np.array(points[max(i-1,0)]);p=p/np.linalg.norm(p);d=np.array([-p[1],p[0]])*w/2
  for xx,yy in [np.array([x,y])-d,np.array([x,y])+d]:v.append([xx,yy,surf(xx,yy,r)])
 for i in range(len(points)-1):a=2*i;f.extend([[a,a+2,a+3],[a,a+3,a+1]])
 m=tm.Trimesh(vertices=v,faces=f,process=False);return m
# eye height, eyebrow inner/outer heights, mouth shape
states={'neutral':(.024,.079,.079,'flat'),'happy':(.011,.087,.087,'smile'),'angry':(.016,.059,.098,'frown'),'surprised':(.038,.107,.107,'open'),'worried':(.023,.103,.067,'frown'),'dazed':(.020,.074,.090,'wobble')}
for name,(ey,inner,outer,mouth) in states.items():
 a=Asset();a.add('face_cover',patch(),'face')
 for side in [-1,1]:
  lab='L' if side>0 else 'R';x=.074*side
  if name=='happy':a.add('eye_'+lab,line([(x-.024,.028),(x,.044),(x+.024,.028)],.010),'ink')
  elif name=='dazed':
   a.add('eye_'+lab,tm.util.concatenate([line([(x-.019,.014),(x+.019,.052)],.009),line([(x-.019,.052),(x+.019,.014)],.009)]),'ink')
  else:
   a.add('eye_'+lab,disk(x,.031,.029,ey),'eye_white');a.add('pupil_'+lab,disk(x,.031,.012,min(.018,ey*.72),.258),'ink')
  a.add('brow_'+lab,line([(side*.045,inner),(side*.077,(inner+outer)/2+.005),(side*.108,outer)],.011),'ink')
 if mouth=='open':a.add('mouth',disk(0,-.075,.030,.038,.256),'ink')
 else:
  points={'flat':[(-.048,-.078),(0,-.080),(.048,-.078)],'smile':[(-.054,-.061),(-.028,-.089),(0,-.096),(.028,-.089),(.054,-.061)],'frown':[(-.048,-.095),(-.024,-.072),(0,-.065),(.024,-.072),(.048,-.095)],'wobble':[(-.047,-.079),(-.023,-.063),(0,-.084),(.023,-.070),(.047,-.083)]}[mouth];a.add('mouth',line(points,.012),'ink')
 save(a,F+name+'.glb','ART-004D-'+name,'Head-local '+name+' expression overlay',{'attachment':{'joint':'head','translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'inherit_uniform_scale':True},'rig':rigref,'state':name,'face_material_binding':'Match existing variant face material override on face_cover; opaque patch masks original eye geometry. One state instance only; swap, no simultaneous overlays.','known_limitations':['No facial bones, morph targets, speech animation or blink; head-local swap. Variant skin matching and posed clipping runtime pending.']})
# Three gear slots with distinct silhouette and no character collider changes.
# upper dome open lower edge: use sphere cap ring

def cap_mesh(r=.251,min_y=.108):
 n=24;rows=5;v=[[0,r,0]];f=[];theta_max=math.acos(min_y/r)
 for j in range(1,rows+1):t=theta_max*j/rows
 for j in range(1,rows+1):
  t=theta_max*j/rows
  for i in range(n):a=2*math.pi*i/n;v.append([r*math.sin(t)*math.cos(a),r*math.cos(t),r*math.sin(t)*math.sin(a)])
 for i in range(n):f.append([0,1+(i+1)%n,1+i])
 for j in range(rows-1):a=1+j*n;b=a+n
 for j in range(rows-1):
  a=1+j*n;b=a+n
  for i in range(n):k=(i+1)%n;f.extend([[a+i,a+k,b+k],[a+i,b+k,b+i]])
 m=tm.Trimesh(vertices=v,faces=f,process=False);# verify outward by radial dot; flip if needed
 if np.mean(np.sum(m.triangles_center*m.face_normals,axis=1))<0:m.invert()
 return m

def gear(name,j,slot,a,notes):
 save(a,G+name+'.glb','ART-004E-'+name,name.replace('_',' '),{'attachment':{'joint':j,'translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'inherit_uniform_scale':True},'rig':rigref,'proposed_slot':slot,'known_limitations':[notes,'Visual equipment only; no stats, loot values, armor physics or runtime compatibility claims.']})
a=Asset();a.add('helmet_shell',cap_mesh(),'gear_navy');a.add('crest',box([.055,.025,.12]),'gear_gold',[0,.253,0]);gear('ridge_helmet','head','head',a,'Cap brim above face patch except possible raised-brow overlap; no full armor shell; verify variant/accessory conflicts.')
a=Asset();a.add('chest_plate',box([.25,.13,.045]),'gear_teal',[0,0,.094]);a.add('center_badge',box([.065,.072,.015]),'gear_gold',[0,0,.122]);a.add('upper_trim',box([.25,.025,.015]),'gear_light',[0,.065,.113]);gear('harbour_guard','chest','torso',a,'Front-only plate avoids shoulder articulation; rest-fit against chest proxy, verify dynamic arm clipping.')
a=Asset();# forearm axis follows A-pose child translation
axis=np.array([.13,-.2,0]);axis/=np.linalg.norm(axis);T=tm.geometry.align_vectors([0,0,1],axis);m=tm.creation.annulus(r_min=.044,r_max=.063,height=.10,sections=16);m.apply_transform(T);a.add('cuff_ring',m,'gear_dark',axis*.075);a.add('cuff_emblem',box([.065,.043,.022]),'gear_gold',axis*.075+[0,0,.065]);gear('pulse_cuff_L','forearm_L','forearm_L',a,'One left forearm visual cuff; annular bore clears nominal proxy radius; verify wrist motion.')
write(D/'manifest.json',{'delivery_id':'ART-004','version':'0.3','status':'generated_pending_validation','source_issues':[28,29,30],'assets':manifest,'dependencies':[rigref,{'source_pr':16,'fleet':fleet}],'proposals':'All new paths, IDs, states and slots are art-side proposals; no shared contract changes. Generic fictional facade category only.'})
