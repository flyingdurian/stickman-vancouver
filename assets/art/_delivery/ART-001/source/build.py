from pathlib import Path
import json, struct, math, hashlib, zipfile
import numpy as np
import trimesh as tm
from collections import defaultdict
ROOT=Path(__file__).resolve().parent/'delivery'
ART=ROOT/'assets/art'; CH=ART/'characters'; WO=ART/'world'; DEL=ART/'_delivery/ART-001'
for d in [CH,WO,DEL]: d.mkdir(parents=True,exist_ok=True)
PALETTE={
 'ink':('#303B43',.78,0),'body':('#536671',.83,0),'accent':('#738E91',.74,0),'face':('#D8C6AA',.85,0),'eye':('#202A32',.9,0),'shoe':('#26333B',.82,0),
 'sail':('#F4F1E7',.8,0),'sail_edge':('#A9B9BA',.68,.15),'concrete':('#A4ABA8',.9,0),'dark_concrete':('#66777B',.86,0),'glass':('#42656F',.32,.18),'glass_light':('#7799A0',.35,.15),'steel':('#6F8083',.58,.35),'blackened':('#374746',.7,.25),'bronze':('#8F7251',.6,.42),'brass':('#C2A36C',.54,.5),'dial':('#E8DCC1',.8,0),'letter':('#F1E8D3',.8,0),'sign':('#39675E',.75,0),'brick':('#957165',.9,0),'door':('#435B60',.72,0),'lamp':('#F5E5B6',.42,0),'roof':('#56696B',.83,0), 'navy':('#3D5467',.83,0),'ochre':('#A98754',.83,0),'plum':('#70576C',.83,0),'moss':('#66775D',.83,0),'rust':('#A26D54',.83,0),'slate':('#5C6F81',.83,0)}
def linear(h):
 c=[int(h[i:i+2],16)/255 for i in (1,3,5)];return [((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in c]
def dump(p,data):p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def box(c,s):
 m=tm.creation.box(extents=s);m.apply_translation(c);return m
def ball(c,r,sub=2,scale=None):
 m=tm.creation.icosphere(subdivisions=sub,radius=r)
 if scale is not None:m.apply_scale(scale)
 m.apply_translation(c);return m
def rod(a,b,r,sections=10,r2=None):
 a,b=np.array(a,float),np.array(b,float);v=b-a;h=np.linalg.norm(v)
 if r2 is None:m=tm.creation.cylinder(radius=r,height=h,sections=sections)
 else:
  ang=np.linspace(0,2*np.pi,sections,endpoint=False); vv=[[rr*np.cos(t),rr*np.sin(t),z] for rr,z in [(r,-h/2),(r2,h/2)] for t in ang]; vv.extend([[0,0,-h/2],[0,0,h/2]]);ff=[]
  for i in range(sections):
   j=(i+1)%sections;ff.extend([[i,j,j+sections],[i,j+sections,i+sections],[2*sections,j,i],[2*sections+1,i+sections,j+sections]])
  m=tm.Trimesh(vv,ff,process=False)
 m.apply_transform(tm.geometry.align_vectors([0,0,1],v/h));m.apply_translation((a+b)/2);return m

def tube(a,b,r,sections=10):return rod(a,b,r,sections)
def rounded(x):return np.round(x,6).tolist()
def proxy_box(name,c,s):return {'node':name,'shape':'box','center_m':list(c),'size_m':list(s),'rotation_xyzw':[0,0,0,1]}
def proxy_capsule(name,a,b,r):return {'node':name,'shape':'capsule','endpoint_centers_m':[list(a),list(b)],'radius_m':r,'definition':'hemisphere centers; total length = endpoint distance + 2r'}
def proxy_sphere(name,c,r):return {'node':name,'shape':'sphere','center_m':list(c),'radius_m':r}

class GLB:
 def __init__(self,name):
  self.g={'asset':{'version':'2.0','generator':'ART-001 original procedural mesh builder'},'scene':0,'scenes':[{'name':name,'nodes':[]}],'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'buffers':[{'byteLength':0}]};self.buf=bytearray();self.mat={};self.preview=[];self.tris=0
 def node(self,name,parent=None,t=(0,0,0),**kwargs):
  n={'name':name,'translation':list(t),**kwargs};i=len(self.g['nodes']);self.g['nodes'].append(n)
  if parent is None:self.g['scenes'][0]['nodes'].append(i)
  else:self.g['nodes'][parent].setdefault('children',[]).append(i)
  return i
 def material(self,k):
  if k not in self.mat:
   h,r,m=PALETTE[k];p={'baseColorFactor':linear(h)+[1],'roughnessFactor':r,'metallicFactor':m};self.mat[k]=len(self.g['materials']);self.g['materials'].append({'name':k,'pbrMetallicRoughness':p,**({'doubleSided':True} if k=='sail' else {})})
  return self.mat[k]
 def acc(self,a,kind,target=None,minmax=False):
  a=np.ascontiguousarray(a);ct={np.dtype('float32'):5126,np.dtype('uint32'):5125,np.dtype('uint16'):5123}[a.dtype];self.buf.extend(b'\0'*(-len(self.buf)%4));off=len(self.buf);self.buf.extend(a.tobytes());vi=len(self.g['bufferViews']);view={'buffer':0,'byteOffset':off,'byteLength':a.nbytes};
  if target:view['target']=target
  self.g['bufferViews'].append(view);x={'bufferView':vi,'componentType':ct,'count':len(a),'type':kind}
  if minmax:x.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
  i=len(self.g['accessors']);self.g['accessors'].append(x);return i
 def mesh(self,name,parts,skinned=False):
  # parts = (material, trimesh, joint-index or None); batch by material
  groups=defaultdict(list)
  for k,m,j in parts:groups[k].append((m,j))
  prim=[]
  for k,items in groups.items():
   vv=[];nn=[];ff=[];jj=[];offset=0
   for m,j in items:
    v=np.asarray(m.vertices,dtype='<f4');n=np.asarray(m.vertex_normals,dtype='<f4');f=np.asarray(m.faces,dtype=np.uint32)+offset;vv.append(v);nn.append(n);ff.append(f);offset+=len(v)
    if skinned:
     a=np.zeros((len(v),4),dtype='<u2');a[:,0]=j;jj.append(a)
    self.tris+=len(f)
   v=np.concatenate(vv);n=np.concatenate(nn);f=np.concatenate(ff).ravel().astype('<u4');idx=self.acc(f,'SCALAR',34963);attrs={'POSITION':self.acc(v,'VEC3',34962,True),'NORMAL':self.acc(n,'VEC3',34962)}
   if skinned:
    w=np.zeros((len(v),4),dtype='<f4');w[:,0]=1;attrs.update(JOINTS_0=self.acc(np.concatenate(jj),'VEC4',34962),WEIGHTS_0=self.acc(w,'VEC4',34962))
   prim.append({'attributes':attrs,'indices':idx,'material':self.material(k),'mode':4})
  i=len(self.g['meshes']);self.g['meshes'].append({'name':name,'primitives':prim});return i
 def part(self,name,parts,parent=None,t=(0,0,0),**kwargs):
  i=self.node(name,parent,t,**kwargs);self.g['nodes'][i]['mesh']=self.mesh(name,[(k,m,None) for k,m in parts]);return i
 def write(self,path):
  self.buf.extend(b'\0'*(-len(self.buf)%4));self.g['buffers'][0]['byteLength']=len(self.buf);j=json.dumps(self.g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=bytes(self.buf);path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b)
  return self.tris

# ART-001A: root + 17 named body joints, single skin, rigid weights, feet exactly at ground.
g=GLB('stickman_base'); bones=[('root',None,(0,0,0)),('pelvis','root',(0,.87,0)),('spine','pelvis',(0,1.04,0)),('chest','spine',(0,1.21,0)),('neck','chest',(0,1.32,0)),('head','neck',(0,1.52,0)),('upper_arm_L','chest',(.145,1.215,0)),('forearm_L','upper_arm_L',(.31,1.015,0)),('hand_L','forearm_L',(.44,.815,0)),('upper_arm_R','chest',(-.145,1.215,0)),('forearm_R','upper_arm_R',(-.31,1.015,0)),('hand_R','forearm_R',(-.44,.815,0)),('thigh_L','pelvis',(.105,.86,0)),('shin_L','thigh_L',(.12,.46,0)),('foot_L','shin_L',(.125,.095,0)),('thigh_R','pelvis',(-.105,.86,0)),('shin_R','thigh_R',(-.12,.46,0)),('foot_R','shin_R',(-.125,.095,0))]
B={n:np.array(p,float) for n,_,p in bones}; J={}; bm=[];coll=[];parts=[]
for name,par,p in bones:
 local=B[name]-(B[par] if par else 0);J[name]=g.node(name,J[par] if par else None,rounded(local));bm.append({'name':name,'parent':par,'local_translation_m':rounded(local),'local_rotation_xyzw':[0,0,0,1],'local_scale':[1,1,1],'rest_world_translation_m':list(p),'joint_index':J[name]})
def rpart(b,k,m):parts.append((k,m,J[b]))
def limb(b,end,r,k='body',r2=None):
 a=B[b];e=B[end];d=e-a; rpart(b,k,rod(a,e,r,10,r2));rpart(b,k,ball(a,r,1));coll.append(proxy_capsule(b,[0,0,0],rounded(d),r))
# narrow pelvis/chest; rounded joints, no human anatomy sculpting
rpart('pelvis','ink',ball(B['pelvis'],.10,2,(1.36,.65,.85)));coll.append(proxy_box('pelvis',(0,0,0),(.27,.13,.17)))
limb('spine','chest',.066,'body',.084);rpart('pelvis','body',rod(B['pelvis'],B['spine'],.066,10)); # pelvis collider includes torso stalk via second proxy
coll.append(proxy_capsule('pelvis',[0,0,0],rounded(B['spine']-B['pelvis']),.066))
rpart('chest','body',ball(B['chest'],.095,2,(1.67,.80,.78)));rpart('chest','accent',rod([-.137,1.223,0],[.137,1.223,0],.045,10));coll.append(proxy_box('chest',(0,0,0),(.32,.16,.15)))
limb('neck','head',.040,'ink');rpart('chest','ink',rod(B['chest'],B['neck'],.045,10));coll.append(proxy_capsule('chest',[0,0,0],rounded(B['neck']-B['chest']),.045))
rpart('head','face',ball(B['head'],.23,3));coll.append(proxy_sphere('head',[0,0,0],.23))
for s in [-1,1]:rpart('head','eye',ball([s*.075,1.55,.213],.020,2,(.82,1.2,.65)))
for side in ['L','R']:
 limb('upper_arm_'+side,'forearm_'+side,.043,'body',.037);limb('forearm_'+side,'hand_'+side,.037,'ink',.032)
 b='hand_'+side;rpart(b,'face',ball(B[b]+[0,-.027,0],.052,2,(.78,1.25,.72)));coll.append(proxy_sphere(b,[0,-.027,0],.052))
 limb('thigh_'+side,'shin_'+side,.052,'ink',.043);limb('shin_'+side,'foot_'+side,.042,'body',.034)
 b='foot_'+side;c=B[b]+[0,-.047,.062];rpart(b,'shoe',box(c,[.105,.096,.235]));coll.append(proxy_box(b,[0,-.047,.062],[.105,.096,.235]))
# All vertices have exactly one joint weight; inverse binds are column-major.
ib=[]
for n,_,_ in bones:
 a=np.eye(4);a[:3,3]=-B[n];ib.append(a.T.flatten())
ibacc=g.acc(np.array(ib,dtype='<f4'),'MAT4');g.g['skins']=[{'name':'stickman_shared_rigid_skin','joints':[J[n] for n,_,_ in bones],'skeleton':J['root'],'inverseBindMatrices':ibacc}]
mesh=g.mesh('stickman_body',parts,True);g.node('stickman_geometry',mesh=mesh,skin=0)
g.write(CH/'stickman_base.glb')
rigmeta={'rig_type':'glTF skin; 100% one-joint weights per vertex (rigid segments)','units':'metre','up_axis':'+Y','forward_axis':'+Z','nominal_height_m':1.75,'origin':'ground between feet','rest_pose':'A-pose, all local joint rotations identity, consistent axis basis; limb angles defined by child translation','joint_transforms':bm,'collision_proxies':coll,'root_proxy':None,'root_proxy_reason':'nonphysical locomotion/reference root; pelvis and 16 other named physical joints carry proxies','collision_space':'named joint local coordinates; proxies only, not embedded collision meshes; gameplay owns masses, joints, constraints, layers','materials':list(g.mat),'lod_intent':'LOD0 only, reuse one skin; later lower head tessellation and consolidate materials for distant crowds','limitations':['No animation clips, no engine-specific physics resources; runtime integration owned by lead.','Rig has rigid articulated geometry, not deforming clothing.']}
dump(CH/'stickman_base.rig.json',rigmeta)

# ART-001B: six presets, same rig, no bone mutations. Accessory primitives specified in bone-local space.
accessories={
 'none':{'type':'none'},
 'beanie':{'attach_joint':'head','primitives':[{'shape':'ellipsoid','center_m':[0,.137,0],'radii_m':[.203,.105,.203],'material_slot':'accent'}]},
 'cap':{'attach_joint':'head','primitives':[{'shape':'ellipsoid','center_m':[0,.14,0],'radii_m':[.205,.09,.205],'material_slot':'accent'},{'shape':'box','center_m':[0,.092,.212],'size_m':[.25,.018,.16],'material_slot':'accent'}]},
 'scarf':{'attach_joint':'neck','primitives':[{'shape':'ellipsoid','center_m':[0,.022,0],'radii_m':[.085,.045,.085],'material_slot':'accent'},{'shape':'box','center_m':[.055,-.09,.07],'size_m':[.05,.19,.025],'material_slot':'accent'}]},
 'backpack':{'attach_joint':'chest','primitives':[{'shape':'box','center_m':[0,-.115,-.117],'size_m':[.23,.32,.16],'material_slot':'accent'}]},
 'crossbody_bag':{'attach_joint':'pelvis','primitives':[{'shape':'box','center_m':[.145,.065,.065],'size_m':[.15,.19,.105],'material_slot':'accent'}]}}
variants=[]
for i,(name,scale,body,accent,face,acc) in enumerate([
 ('harbour_commuter',1.03,'#455D70','#91A1A2','#C9A88B','backpack'),('gastown_regular',.98,'#66775D','#AF925E','#D5B69B','beanie'),('waterfront_runner',1.08,'#536B79','#A26D54','#946E55','cap'),('rainy_day_shopper',.93,'#70576C','#A39AAB','#E2C7A8','scarf'),('late_shift_worker',1.00,'#4D585B','#B38D5E','#B48B70','crossbody_bag'),('downtown_visitor',1.12,'#6B7D85','#78978C','#D0A88E','none')]):
 variants.append({'id':name,'base_rig':'assets/art/characters/stickman_base.glb','uniform_scale':scale,'nominal_height_m':round(1.75*scale,4),'proportions':{'uniform_scale':scale,'joint_offsets_unchanged':True},'material_overrides_srgb_hex':{'body':body,'accent':accent,'face':face},'accessory_ids':[acc] if acc!='none' else []})
dump(CH/'variants.json',{'request_id':'ART-001B','version':'0.3','base_rig':'assets/art/characters/stickman_base.glb','scale_range':[.88,1.12],'variant_format_status':'art-side descriptive proposal, runtime adapter not yet approved','palette_encoding':'sRGB hex; convert to linear PBR baseColorFactor','accessory_catalog':accessories,'variants':variants})

# World models. All geometry procedural, no logos/textures.
def new_world(name):
 x=GLB(name);r=x.node(name);return x,r

def save_world(g,path,colliders,notes,**extra):
 g.write(path);dump(path.with_suffix('.colliders.json'),{'units':'metre','up_axis':'+Y','forward_axis':'+Z','origin':'ground-level asset root','collider_space':'named node local coordinates','collision_proxies':colliders,'materials':list(g.mat),'lod_intent':notes,**extra})

# Canada Place: five individually named tensioned sail surfaces, trapezoidal bases, piers.
g,r=new_world('canada_place'); parts=[('concrete',box((0,1.1,0),(34,2.2,116))),('dark_concrete',box((0,2.45,0),(31,0.5,111))),('glass',box((0,4.65,0),(27,4.0,103))),('sail_edge',box((0,6.75,0),(30,.35,105))),('concrete',box((0,2.35,52),(32,.3,8)))]
for x in [-15.7,15.7]:
 for z in np.arange(-49,51,7):parts.append(('steel',box((x,3.8,z),(.26,2.6,.32))))
g.part('waterfront_base',parts,r)
for i,z in enumerate([-40,-20,0,20,40],1):
 # Each membrane runs longitudinally along z, sweeping up to ridge and down to side edges. Curved patches meet at a sculpted sail ridge.
 nx,nz=8,12;v=[];f=[]
 for k in range(nz+1):
  t=k/nz; zz=-9.1+18.2*t;ridge_x=2.0*(2*t-1);h=7.1+13.2*(math.sin(math.pi*t)**.72)
  for j in range(nx+1):
   u=-1+2*j/nx;x=(1-abs(u))*ridge_x+u*13.8;y=7.05+(h-7.05)*(1-abs(u)**.72);v.append([x,y,zz])
 for k in range(nz):
  for j in range(nx):a=k*(nx+1)+j;f.extend([[a,a+nx+1,a+1],[a+1,a+nx+1,a+nx+2]])
 m=tm.Trimesh(v,f,process=False); pp=[('sail',m),('steel',rod((0,6.8,0),(0,20.8,0),.19,8)),('sail_edge',rod((-13.8,7.05,-9.1),(-13.8,7.05,9.1),.13,8)),('sail_edge',rod((13.8,7.05,-9.1),(13.8,7.05,9.1),.13,8))]
 g.part(f'sail_{i:02d}',pp,r,(0,0,z))
save_world(g,WO/'canada_place.glb',[proxy_box('waterfront_base',(0,1.35,0),(34,2.7,116)),proxy_box('waterfront_base',(0,4.65,0),(27,4,103))],'LOD0 only; far LOD preserve five sail peaks, eliminate posts and merge podium; roof non-walkable by default pending lead.',design_dimensions_m=[34,20.8,116],scale_note='Fictionalized landmark dimensions, not surveyed; art silhouette only.')

# Harbour Centre: stepped office block, shaft, faceted saucer and antenna.
g,r=new_world('harbour_centre');pp=[('concrete',box((0,1.3,0),(42,2.6,37))),('glass',box((0,43.3,0),(30,81.4,27))),('dark_concrete',box((0,86,0),(26,4,23)))]
for y in np.arange(5.5,83,3.5):pp.append(('concrete',box((0,float(y),0),(30.4,.33,27.4))))
for x in [-12,-6,0,6,12]:pp.extend([('steel',box((x,43.3,13.6),(.24,81.4,.18))),('steel',box((x,43.3,-13.6),(.24,81.4,.18)))])
for z in [-10,-5,0,5,10]:pp.extend([('steel',box((15.1,43.3,z),(.18,81.4,.24))),('steel',box((-15.1,43.3,z),(.18,81.4,.24)))])
g.part('office_podium',pp,r);g.part('tower_shaft',[('concrete',rod((0,88,0),(0,130,0),3.6,16,2.7))],r)
pp=[('dark_concrete',rod((0,113,0),(0,119,0),5.5,24,14.1)),('glass',rod((0,119,0),(0,124,0),14.1,32)),('concrete',rod((0,124,0),(0,125.4,0),14.5,32)),('roof',rod((0,125.4,0),(0,128,0),14.2,24,6.2))]
for i in range(32):
 a=i*2*math.pi/32;pp.append(('steel',rod((14.13*math.cos(a),119.1,14.13*math.sin(a)),(14.13*math.cos(a),124,14.13*math.sin(a)),.10,6)))
g.part('observation_deck',pp,r);g.part('antenna',[('steel',rod((0,128,0),(0,146,0),.45,8,.10)),('lamp',ball((0,146,0),.18,1))],r)
save_world(g,WO/'harbour_centre.glb',[proxy_box('office_podium',(0,43,0),(30.4,86,27.4)),proxy_box('office_podium',(0,1.3,0),(42,2.6,37)),{'node':'tower_shaft','shape':'cylinder','center_m':[0,109,0],'radius_m':3.6,'height_m':42,'axis':'+Y'},{'node':'observation_deck','shape':'cylinder','center_m':[0,120.5,0],'radius_m':14.5,'height_m':15,'axis':'+Y'}],'LOD0 only; preserve saucer/antenna silhouette, remove individual mullions/floor bands at distance.',scale_note='Fictionalized approximately 146 m high; no surveyed reconstruction; observation deck not an accessible interior.')

# Gastown Steam Clock: four physical faces, hour/minute hands, steam socket.
g,r=new_world('steam_clock');pp=[('blackened',box((0,.12,0),(1.26,.24,1.26))),('bronze',box((0,.38,0),(1.08,.28,1.08))),('blackened',box((0,1.83,0),(.71,2.63,.71))),('glass',box((0,1.86,.37),(.51,1.80,.026))),('glass',box((0,1.86,-.37),(.51,1.80,.026))),('glass',box((.37,1.86,0),(.026,1.80,.51))),('glass',box((-.37,1.86,0),(.026,1.80,.51))),('bronze',box((0,3.18,0),(1.04,.18,1.04))),('blackened',box((0,3.72,0),(1.05,.96,1.05))),('bronze',box((0,4.24,0),(1.21,.12,1.21))),('blackened',rod((0,4.30,0),(0,4.61,0),.69,4,.36))]
for x in [-.40,.40]:
 for z in [-.40,.40]:pp.append(('bronze',rod((x,.52,z),(x,3.15,z),.045,8)))
for x,z,h in [(0,0,.44),(-.21,-.21,.23),(.21,-.21,.23),(-.21,.21,.23),(.21,.21,.23)]:pp.append(('brass',rod((x,4.46,z),(x,4.46+h,z),.068,10)))
g.part('clock_case',pp,r)
for i,(name,d,u) in enumerate([('front',(0,0,1),(1,0,0)),('right',(1,0,0),(0,0,-1)),('back',(0,0,-1),(-1,0,0)),('left',(-1,0,0),(0,0,1))]):
 d=np.array(d);u=np.array(u);c=np.array([0,3.73,0])+d*.536
 def p(x,y,depth=0):return c+x*u+np.array([0,y,0])+d*depth
 pp=[('brass',rod(c-d*.015,c+d*.022,.432,32)),('dial',rod(c+d*.022,c+d*.036,.391,32))]
 for k in range(12):
  a=k*math.pi/6; rr=.33 if k%3 else .30;pp.append(('eye',rod(p(rr*math.sin(a),rr*math.cos(a),.045),p(.365*math.sin(a),.365*math.cos(a),.045),.011 if k%3 else .017,6)))
 # clock at 10:10, static art
 for a,length,w in [(math.radians(305),.20,.024),(math.radians(60),.29,.015)]:pp.append(('eye',rod(p(0,0,.057),p(length*math.sin(a),length*math.cos(a),.057),w,8)))
 pp.append(('brass',ball(p(0,0,.063),.034,1)));g.part('face_'+name,pp,r)
g.node('steam_emitter',r,(0,4.93,0),extras={'direction':[0,1,0]})
save_world(g,WO/'steam_clock.glb',[proxy_box('clock_case',(0,.12,0),(1.26,.24,1.26)),proxy_box('clock_case',(0,1.68,0),(1.08,2.88,1.08)),proxy_box('clock_case',(0,3.74,0),(1.21,1.24,1.21))],'LOD0 only; distant faces can collapse to flat dial disks.',sockets=[{'name':'steam_emitter','node':'steam_emitter','translation_m':[0,4.93,0],'rotation_xyzw':[0,0,0,1],'direction':[0,1,0],'space':'asset root'}],limitations=['Clock hands static at 10:10; no steam VFX or runtime clock mechanism.'])

# Street kit: six reusable module-root nodes; stage offsets are NOT a map.
g,r=new_world('street_kit');modules=[];coll=[]
def module(name,offset,parts,proxies,sockets=None):
 n=g.node(name,r,offset,extras={'module_root':True});g.part(name+'_geometry',parts,n);modules.append({'id':name,'node':name,'stage_translation_m':list(offset),'local_origin':'ground centre; reset stage translation when instancing','sockets':sockets or []});coll.extend(proxies);return n
module('lamppost',(-8,0,0),[('blackened',rod((0,0,0),(0,.24,0),.20,12,.15)),('blackened',rod((0,.24,0),(0,3.65,0),.065,12,.045)),('blackened',rod((0,3.6,0),(.43,3.95,0),.045,10)),('blackened',rod((.43,3.95,0),(.43,4.12,0),.16,8,.10)),('lamp',rod((.43,3.72,0),(.43,3.95,0),.11,8,.16)),('blackened',rod((.43,3.68,0),(.43,3.72,0),.13,8))],[proxy_capsule('lamppost',[0,.18,0],[0,3.65,0],.09),proxy_box('lamppost',[0,.12,0],[.4,.24,.4])])
module('bollard',(-6,0,0),[('blackened',rod((0,0,0),(0,.08,0),.16,12)),('blackened',rod((0,.08,0),(0,.81,0),.10,12)),('bronze',rod((0,.75,0),(0,.83,0),.105,12)),('blackened',ball((0,.83,0),.10,2,(1,.65,1)))],[{'node':'bollard','shape':'cylinder','center_m':[0,.45,0],'radius_m':.16,'height_m':.90,'axis':'+Y'}])
module('curb',(-3.4,0,0),[('concrete',box((0,.075,0),(2.0,.15,.30))),('dark_concrete',box((0,.012,.25),(2.0,.024,.20)))],[proxy_box('curb',[0,.075,0],[2,.15,.3])])
# geometry glyphs 5x7, thin rectangular pixels, no fonts or textures.
FONT={'W':['10001','10001','10001','10101','10101','11011','10001'],'A':['01110','10001','10001','11111','10001','10001','10001'],'T':['11111','00100','00100','00100','00100','00100','00100'],'E':['11111','10000','10000','11110','10000','10000','11111'],'R':['11110','10001','10001','11110','10100','10010','10001'],'S':['01111','10000','10000','01110','00001','00001','11110'],'C':['01111','10000','10000','10000','10000','10000','01111'],'O':['01110','10001','10001','10001','10001','10001','01110'],'D':['11110','10001','10001','10001','10001','10001','11110'],'V':['10001','10001','10001','10001','10001','01010','00100'],'G':['01111','10000','10000','10111','10001','10001','01110'],'N':['10001','11001','10101','10011','10001','10001','10001'],'I':['11111','00100','00100','00100','00100','00100','11111'],'L':['10000','10000','10000','10000','10000','10000','11111'],' ':['00000']*7}
def letters(word,y,z,px=.024):
 out=[];width=(len(word)*6-1)*px
 for i,ch in enumerate(word):
  for j,row in enumerate(FONT[ch]):
   for k,on in enumerate(row):
    if on=='1':out.append(('letter',box((-width/2+(i*6+k+.5)*px,y+(3-j)*px,z),(px*.90,px*.90,.006))))
 return out
pp=[('steel',rod((0,0,0),(0,3.15,0),.048,10)),('sign',box((0,2.78,0),(1.58,.28,.065))),('sign',box((0,3.10,0),(1.58,.28,.065)))]+letters('WATER ST',3.10,.036)+letters('CORDOVA ST',2.78,.036,.021)
module('street_sign',(-.6,0,0),pp,[proxy_capsule('street_sign',[0,.05,0],[0,3.15,0],.05)])
# storefront open doorway: two columns and header; separate door module can be aligned in opening.
pp=[('brick',box((-1.70,1.6,0),(.42,3.2,.34))),('brick',box((1.70,1.6,0),(.42,3.2,.34))),('brick',box((0,2.92,0),(3.4,.56,.34))),('roof',box((0,3.25,.14),(3.9,.15,.70))),('dark_concrete',box((-1.00,.13,0),(1.00,.26,.35))),('dark_concrete',box((1.00,.13,0),(1.00,.26,.35))),('glass',box((-1.00,1.37,0),(1.00,2.22,.12))),('glass',box((1.00,1.37,0),(1.00,2.22,.12))),('door',box((-.51,1.30,0),(.07,2.6,.19))),('door',box((.51,1.30,0),(.07,2.6,.19))),('door',box((0,2.55,0),(1.09,.10,.19)))]
for x in [-1.0,1.0]:pp.append(('steel',box((x,1.37,.067),(.035,2.22,.03))))
n=module('storefront',(3.0,0,0),pp,[proxy_box('storefront',[-1.70,1.6,0],[.42,3.2,.34]),proxy_box('storefront',[1.70,1.6,0],[.42,3.2,.34]),proxy_box('storefront',[-1.0,1.37,0],[1.0,2.74,.20]),proxy_box('storefront',[1.0,1.37,0],[1.0,2.74,.20]),proxy_box('storefront',[0,2.92,0],[3.4,.56,.34])], [{'name':'door_mount','translation_m':[0,0,0],'rotation_xyzw':[0,0,0,1],'direction':[0,0,1]}]);g.node('door_mount',n,(0,0,0),extras={'direction':[0,0,1]})
# door pivot at hinge inside centred module; collision proxy attaches to moving leaf.
n=module('door',(6.8,0,0),[('door',box((-.49,1.26,0),(.09,2.52,.16))),('door',box((.49,1.26,0),(.09,2.52,.16))),('door',box((0,2.48,0),(1.06,.10,.16)))],[proxy_box('door',[-.49,1.26,0],[.09,2.52,.16]),proxy_box('door',[.49,1.26,0],[.09,2.52,.16]),proxy_box('door',[0,2.48,0],[1.06,.10,.16]),proxy_box('door_leaf',[.43,1.21,0],[.86,2.42,.09])],[{'name':'interaction_socket','translation_m':[.33,1.10,.12],'rotation_xyzw':[0,0,0,1],'direction':[0,0,1],'space':'door module local'},{'name':'door_hinge','translation_m':[-.43,0,0],'rotation_xyzw':[0,0,0,1],'direction':[0,1,0],'space':'door module local'}]);leaf=g.node('door_hinge',n,(-.43,0,0),extras={'direction':[0,1,0]});g.part('door_leaf',[('door',box((.43,1.21,0),(.86,2.42,.09))),('glass',box((.43,1.72,.051),(.62,.95,.02))),('brass',rod((.76,1.1,.045),(.76,1.1,.12),.025,8))],leaf);g.node('interaction_socket',n,(.33,1.1,.12),extras={'direction':[0,0,1]})
save_world(g,WO/'street_kit.glb',coll,'LOD0 only; simplify small hardware at distance; preserve independent module roots.',modules=modules,stage_note='Default scene displays modular pieces side by side only, not a street layout. Reset each module root translation on instancing. Door leaf proxy moves with door hinge; gameplay owns interaction/hinge constraints.',limitations=['No runtime opening logic or interior geometry; glyphs are static geometry.'])
