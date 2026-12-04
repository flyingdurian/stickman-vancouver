#!/usr/bin/env python3
"""Original ART-003 parametric geometry and fixtures. Run: python build.py REPO_ROOT ART002_ROOT."""
import sys, json, hashlib, math
from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals
from trimesh.transformations import translation_matrix, rotation_matrix
ROOT=Path(sys.argv[1]).resolve(); FLEET=Path(sys.argv[2]).resolve(); ART=ROOT/'assets/art'; OUT=ART/'_delivery/ART-003'
OUT.mkdir(parents=True,exist_ok=True)
PALETTE={'rubber':('#29343a',0,.93),'cone_orange':('#e77736',0,.68),'reflective_cream':('#f4e6c8',0,.52),'steel':('#64747b',.48,.56),'dark_steel':('#35434a',.48,.65),'teal':('#4b8580',0,.76),'dark_teal':('#305650',0,.8),'wood':('#a87650',0,.84),'ochre':('#e3a649',0,.78),'canvas':('#e8d9b9',0,.91),'coral':('#c66955',0,.85),'navy':('#344f65',0,.85),'pale':('#f0ead7',0,.87),'charcoal':('#384449',0,.85)}
MATS={k:PBRMaterial(name=k,baseColorFactor=[int(c[i:i+2],16)/255 for i in (1,3,5)]+[1],metallicFactor=m,roughnessFactor=r) for k,(c,m,r) in PALETTE.items()}
def write(p,d): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def vec(v):return [round(float(x),7) for x in v]
def frustum(rb,rt,h,n=12):
    ang=np.arange(n)*2*np.pi/n; ring=lambda r,y:np.c_[r*np.cos(ang),np.full(n,y),r*np.sin(ang)]
    v=np.vstack([ring(rb,-h/2),ring(rt,h/2),[0,-h/2,0],[0,h/2,0]])
    f=[]
    for i in range(n):
        j=(i+1)%n; f.extend([(i,j,j+n),(i,j+n,i+n),(2*n,j,i),(2*n+1,i+n,j+n)])
    m=trimesh.Trimesh(v,f,process=False);m.fix_normals();return m
class Model:
    def __init__(self,name,folder,id,motion,mass,description):
        self.name=name;self.path=ART/folder/f'{name}.glb';self.id=id;self.motion=motion;self.mass=mass;self.description=description;self.scene=trimesh.Scene(base_frame='asset_root');self.colliders=[];self.sockets=[];self.materials=set();self.parts=[]
    def mesh(self,name,m,mat,pos=(0,0,0),rot=None):
        t=translation_matrix(pos)
        if rot is not None:t=t@rot
        m.visual=TextureVisuals(material=MATS[mat]);self.scene.add_geometry(m,node_name=name,geom_name=name,transform=t,parent_node_name='asset_root');self.materials.add(mat);self.parts.append(name)
    def box(self,name,size,pos,mat,rot=None): self.mesh(name,trimesh.creation.box(extents=size),mat,pos,rot)
    def tube(self,name,r,h,pos,mat,rt=None,n=12):self.mesh(name,frustum(r,r if rt is None else rt,h,n),mat,pos)
    def beam(self,name,a,b,r,mat,n=8):
        a,b=np.array(a),np.array(b);v=b-a;rot=trimesh.geometry.align_vectors([0,1,0],v/np.linalg.norm(v));self.mesh(name,frustum(r,r,np.linalg.norm(v),n),mat,(a+b)/2,rot)
    def proxy(self,id,center,size): self.colliders.append(dict(id=id,node='asset_root',shape='box',center_m=list(center),size_m=list(size),rotation_xyzw=[0,0,0,1]))
    def socket(self,name,pos,direction):
        self.scene.graph.update(frame_to=name,frame_from='asset_root',matrix=translation_matrix(pos));self.sockets.append(dict(node=name,parent='asset_root',translation_m=list(pos),rotation_xyzw=[0,0,0,1],direction_local=list(direction)))
    def finish(self,notes):
        self.path.parent.mkdir(parents=True,exist_ok=True);self.path.write_bytes(self.scene.export(file_type='glb'))
        b=self.scene.bounds; tri=sum(len(m.faces) for m in self.scene.geometry.values()); data=dict(request_id=self.id,id_status='proposed for lead approval',version='0.3',owner='art',status='delivered_pending_validation_and_integration',path=rel(self.path),sha256=sha(self.path),description=self.description,units='metre',up_axis='+Y',forward_axis='+Z',origin='ground center',bounds_m=[vec(x) for x in b],triangles=tri,materials=sorted(self.materials),root_node='asset_root',pivot={'node':'asset_root','translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1]},motion_class_suggestion=self.motion,mass_class_suggestion=self.mass,colliders=self.colliders,sockets=self.sockets,provenance='Original procedural geometry for STICKMAN: VANCOUVER; no external assets, logos or textures.',license='Original project contribution intended for project commercial redistribution; no third-party restrictions.',compatibility='GLB/glTF 2.0 contract v0.3; sidecar conventions proposed; physics mass, impulses and constraints lead-owned',lod_intent='Single lightweight LOD0; instance repeated copies, optional runtime distance culling lead-owned',known_limitations=notes+['Collider proxies approximate visual geometry; no runtime physics or interaction testing.'])
        write(self.path.with_suffix('.delivery.json'),data);return data
models=[]
def new(n,f,id,m,mass,d):return Model(n,f,id,m,mass,d)
p='world/interaction_props';f='world/festival_kit'
a=new('traffic_cone',p,'ART-003A','movable','very_light','Tapered orange rubber cone with reflective band and square weighted base')
a.box('rubber_base',[.36,.045,.36],[0,.0225,0],'rubber');a.tube('lower_cone',.145,.20,[0,.145,0],'cone_orange',.098);a.tube('reflective_band',.098,.115,[0,.3025,0],'reflective_cream',.071);a.tube('upper_cone',.071,.18,[0,.45,0],'cone_orange',.028);a.tube('tip',.028,.016,[0,.548,0],'rubber');a.proxy('base',[0,.0225,0],[.36,.045,.36]);a.proxy('cone_lower',[0,.145,0],[.28,.20,.28]);a.proxy('cone_upper',[0,.395,0],[.14,.30,.14]);a.socket('grip_socket',[0,.48,0],[0,1,0]);models.append(a.finish(['Box compound deliberately avoids a mesh collider; no soft rubber deformation.']))
a=new('anchored_bollard',p,'ART-003B','static','anchored','Rounded capped steel waterfront bollard, bolted base')
a.tube('foot_plate',.145,.045,[0,.0225,0],'dark_steel');a.tube('post',.087,.86,[0,.475,0],'dark_steel',.087);a.tube('cap',.087,.08,[0,.945,0],'steel',.05);a.tube('visibility_band',.09,.065,[0,.78,0],'reflective_cream');
for i in range(4):
 t=i*math.pi/2;a.tube('bolt_'+str(i),.013,.012,[.116*math.cos(t),.051,.116*math.sin(t)],'steel',n=6)
a.proxy('base',[0,.0225,0],[.29,.045,.29]);a.proxy('post',[0,.51,0],[.18,.93,.18]);models.append(a.finish(['Anchored prop suggestion; no movable variant or replacement of ART-001 bollard.']))
a=new('movable_bin',p,'ART-003C','movable','light','Freestanding wheeled teal bin with lid, handle and axle details')
a.box('body',[.50,.67,.49],[0,.44,.015],'teal');a.box('lower_plinth',[.45,.12,.45],[0,.105,.015],'dark_teal');a.box('lid',[.56,.075,.55],[0,.8125,.015],'dark_teal');a.box('lid_lip',[.55,.04,.055],[0,.79,.273],'steel');a.beam('handle',[-.19,.73,-.28],[.19,.73,-.28],.025,'dark_steel');
for sign in [-1,1]:
 x=sign*.263;a.beam(f'wheel_{sign}',[x-.035,.095,-.178],[x+.035,.095,-.178],.095,'rubber',12);a.beam(f'hub_{sign}',[x-.038,.095,-.178],[x+.038,.095,-.178],.035,'steel',8)
a.box('front_foot',[.40,.06,.12],[0,.03,.18],'dark_teal');a.proxy('body',[0,.425,.015],[.5,.73,.49]);a.proxy('lid',[0,.8125,.015],[.56,.075,.55]);a.proxy('feet_wheels',[0,.095,0],[.59,.19,.45]);a.socket('grip_socket',[0,.73,-.28],[0,0,-1]);models.append(a.finish(['Wheels and lid are cosmetic fixed parts; whole bin may move.']))
a=new('lightweight_barrier',p,'ART-003D','movable','light','Orange plastic temporary street divider with feet and contrasting panel')
for x in [-.62,.62]:a.box(f'foot_{x}',[.34,.08,.52],[x,.04,0],'rubber');a.box(f'post_{x}',[.12,.76,.12],[x,.46,0],'cone_orange')
a.box('upper_rail',[1.42,.17,.13],[0,.77,0],'cone_orange');a.box('lower_rail',[1.31,.13,.10],[0,.28,0],'cone_orange');
for i,x in enumerate(np.linspace(-.48,.48,5)):a.box(f'panel_{i}',[.14,.34,.075],[x,.51,0],'reflective_cream' if i%2==0 else 'cone_orange')
a.proxy('panel',[0,.525,0],[1.42,.68,.15]);
for x in [-.62,.62]:a.proxy(f'foot_{x}',[x,.04,0],[.34,.08,.52])
a.socket('grip_socket',[0,.855,0],[0,1,0]);models.append(a.finish(['Panel proxy closes decorative gaps; no deformable plastic.']))
a=new('freestanding_bench',p,'ART-003E','movable','medium','Unbolted slatted bench, freestanding steel feet and wood seat')
for x in [-.65,.65]:
 a.box(f'foot_{x}',[.16,.07,.65],[x,.035,0],'dark_steel');a.box(f'leg_{x}',[.09,.39,.08],[x,.24,0],'dark_steel');a.box(f'backpost_{x}',[.07,.71,.08],[x,.45,-.25],'dark_steel');a.box(f'seatbrace_{x}',[.12,.075,.54],[x,.415,0],'steel')
for i,z in enumerate([-.16,0,.16]):a.box(f'seat_slat_{i}',[1.62,.065,.145],[0,.48,z],'wood')
for i,y in enumerate([.67,.85]):a.box(f'back_slat_{i}',[1.62,.145,.06],[0,y,-.25],'wood')
for x in [-.65,.65]:a.proxy(f'leg_{x}',[x,.25,0],[.17,.50,.65])
a.proxy('seat',[0,.48,0],[1.62,.065,.48]);a.proxy('back',[0,.75,-.25],[1.62,.35,.08]);a.socket('seat_L',[.43,.5125,0],[0,0,1]);a.socket('seat_R',[-.43,.5125,0],[0,0,1]);models.append(a.finish(['Seat sockets are geometric markers only; no sit action or anchoring decision.']))
a=new('festival_banner',f,'ART-003F','static','anchored','Fictional festival entry banner on two slim anchored posts, with pennants')
for x in [-1.55,1.55]:
 a.box(f'base_{x}',[.36,.075,.36],[x,.0375,0],'dark_steel');a.tube(f'pole_{x}',.045,2.63,[x,1.39,0],'steel');a.tube(f'cap_{x}',.065,.055,[x,2.7325,0],'ochre');a.proxy(f'base_{x}',[x,.0375,0],[.36,.075,.36]);a.proxy(f'post_{x}',[x,1.39,0],[.10,2.63,.10]);a.socket('anchor_L' if x>0 else 'anchor_R',[x,0,0],[0,1,0])
a.beam('top_crossbar',[-1.55,2.63,0],[1.55,2.63,0],.025,'dark_steel');a.box('banner_cloth',[2.87,.38,.026],[0,2.43,0],'navy');
for i in range(7):
 x=-1.17+i*.39;mat=['ochre','coral','teal'][i%3];v=np.array([[x-.14,2.24,.016],[x+.14,2.24,.016],[x,2.04,.016],[x-.14,2.24,-.016],[x+.14,2.24,-.016],[x,2.04,-.016]]);m=trimesh.convex.convex_hull(v);a.mesh(f'pennant_{i}',m,mat)
a.socket('banner_attach',[0,2.63,0],[0,1,0]);models.append(a.finish(['Decorative cloth, pennants and high crossbar deliberately non-colliding; clear pedestrian opening; static suggested for posts.']))
a=new('portable_stall',f,'ART-003G','movable','heavy','Compact portable festival stall with striped fabric canopy and counter')
for x in [-.88,.88]:
 for z in [-.60,.60]:
  a.box(f'foot_{x}_{z}',[.21,.065,.21],[x,.0325,z],'dark_steel');a.box(f'pole_{x}_{z}',[.075,2.12,.075],[x,1.12,z],'steel');a.proxy(f'pole_{x}_{z}',[x,1.09,z],[.09,2.18,.09])
a.box('counter',[1.84,.09,.40],[0,.96,.47],'wood');a.box('counter_front',[1.75,.84,.07],[0,.49,.62],'teal');a.box('counter_lower',[1.75,.07,.40],[0,.08,.47],'dark_teal');a.proxy('counter',[0,.51,.48],[1.84,1.02,.43]);
for i in range(8):
 x=-.875+i*.25
 for side in [-1,1]:
  # roof slope about X; each stripe has exact gable pitch
  z=side*.365;rot=rotation_matrix(side*math.atan2(.25,.73),[1,0,0]);a.box(f'canopy_{i}_{side}',[.25,.035,math.hypot(.73,.25)],[x,2.27,z],'canvas' if i%2==0 else 'coral',rot)
a.box('front_valance',[2.0,.18,.04],[0,2.08,.74],'coral');a.box('back_valance',[2.0,.18,.04],[0,2.08,-.74],'canvas');a.socket('service_socket',[0,0,.99],[0,0,1]);a.socket('carry_socket_L',[.88,1.1,0],[1,0,0]);a.socket('carry_socket_R',[-.88,1.1,0],[-1,0,0]);models.append(a.finish(['Canopy decorative/non-colliding; stall movement as one compound body only, suggested heavy; no vendor behavior.']))
a=new('festival_barricade',f,'ART-003H','movable','medium','Silver tubular crowd-control barricade with broad removable feet')
for x in [-.83,.83]:
 a.box(f'foot_{x}',[.18,.06,.54],[x,.03,0],'dark_steel');a.beam(f'post_{x}',[x,.06,0],[x,1.05,0],.032,'steel')
for y in [.28,1.05]:a.beam(f'rail_{y}',[-.83,y,0],[.83,y,0],.031,'steel')
for i,x in enumerate(np.linspace(-.66,.66,9)):a.beam(f'bar_{i}',[x,.28,0],[x,1.05,0],.016,'steel')
a.proxy('panel',[0,.65,0],[1.73,.87,.08]);
for x in [-.83,.83]:a.proxy(f'foot_{x}',[x,.03,0],[.18,.06,.54])
a.socket('grip_socket',[0,1.08,0],[0,1,0]);a.socket('link_L',[.863,.85,0],[1,0,0]);a.socket('link_R',[-.863,.85,0],[-1,0,0]);models.append(a.finish(['Link sockets are alignment markers, not physics constraints; panel proxy closes bar gaps.']))
# Numeric fixtures: retain existing nodes, axes and rest transforms. Quaternion xyzw Hamilton product.
def q(axis,deg):
 v=np.array(axis,float);t=math.radians(deg)/2;return np.r_[v*math.sin(t),math.cos(t)]
def mul(a,b):
 av,bv=a[:3],b[:3];return np.r_[a[3]*bv+b[3]*av+np.cross(av,bv),a[3]*b[3]-np.dot(av,bv)]
def rotv(q,v):return mul(mul(q,np.r_[v,0]),np.r_[-q[:3],q[3]])[:3]
fleet=[]
for name in ['sedan','hatchback','police_cruiser']:
 dpath=FLEET/f'assets/art/vehicles/{name}.delivery.json';d=json.loads(dpath.read_text());gp=dpath.with_name(name+'.glb');assert sha(gp)==d['sha256']
 nodes=d['node_transforms'];rows=[]
 for label,angle,steer,dist in [('rest',0,0,0),('door_half_open',30,0,0),('door_open',60,0,0),('rolling_left',0,25,1.0),('rolling_right',0,-25,1.0),('return_rest',0,0,0)]:
  transforms={};spin=math.degrees(dist/d['wheel_radius_m']) # +X rotation yields +Z rolling
  for n in d['door_nodes']:
   side=n.split('_')[-2];qq=q(d['door_hinge_axis_local'],angle*d['door_open_sign_by_side'][side]);c=next(x for x in d['colliders'] if x['node']==n);transforms[n]={'translation_m':nodes[n]['translation_m'],'rotation_xyzw':vec(qq),'expected_proxy_center_root_m':vec(np.array(nodes[n]['translation_m'])+rotv(qq,c['center_m']))}
  for n in d['wheel_nodes']:
   qq=mul(q(d['front_steer_axis_local'],steer if 'front' in n else 0),q(d['wheel_spin_axis_local'],spin));transforms[n]={'translation_m':nodes[n]['translation_m'],'rotation_xyzw':vec(qq),'expected_axle_root':vec(rotv(qq,[1,0,0]))}
  rows.append({'id':label,'door_open_deg_unsigned':angle,'front_steer_deg':steer,'reference_travel_m':dist,'wheel_spin_deg':round(spin,7),'nodes':transforms})
 fleet.append({'asset':d['path'],'asset_sha256':d['sha256'],'source_sidecar_sha256':sha(dpath),'wheel_radius_m':d['wheel_radius_m'],'socket_expectations':d['sockets'],'frames':rows})
fixture=ART/'vehicles/fixtures/ART-003_pose_fixtures.json';write(fixture,{'request_id':'ART-003I','version':'0.3','id_status':'proposed for lead approval','purpose':'Independent numeric reference poses, not a runtime action timeline or permission logic. All door poses show all four doors for test only.','convention':'local parent asset_root; xyzw unit quaternion; right-handed; front wheel Qy(steer) * Qx(spin), rear Qx(spin); +X spin for +Z translation; entry direction points out; seat direction +Z. Socket transforms unchanged in all poses.','reference_commit':'2b6cee4da1f1ebefa9fecd57d52901e5fc66eb09','vehicles':fleet})
write(fixture.with_suffix('.delivery.json'),{'request_id':'ART-003I','id_status':'proposed for lead approval','version':'0.3','owner':'art','path':rel(fixture),'sha256':sha(fixture),'status':'delivered_pending_validation_and_integration','units':'metres, degrees, normalized quaternion xyzw','provenance':'Original numeric fixtures derived from verified ART-002 sidecars; no external assets.','license':'Original project contribution intended for project commercial redistribution.','compatibility':'ART-002 PR #16 exact vehicle assets and pivots, contract 0.3; not an engine format','known_limitations':['No animation clips, actor path, timing, IK, obstruction, seat transfer or runtime physics semantics.']})
print('Generated',len(models),'GLBs and fixtures')
