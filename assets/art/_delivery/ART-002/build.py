"""Original ART-002 procedural asset source. Python 3 + numpy + trimesh. Run with delivery root."""
import sys, json, math, hashlib
from pathlib import Path
import numpy as np
import trimesh as tm
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
R=Path(sys.argv[1]); A=R/'assets/art'; D=A/'_delivery/ART-002'; D.mkdir(parents=True,exist_ok=True)
P={'rubber':('#252A2D',0,.87),'rim':('#A4B1B6',.68,.37),'hub':('#56636B',.45,.48),'glass':('#54737E',.14,.19),'trim':('#303B43',.18,.56),'headlamp':('#E1E8CC',.05,.25),'tail':('#9B3336',.05,.33),'amber':('#D29B43',.05,.36),'white':('#DDE2DC',.1,.47),'red_light':('#B53D48',.05,.3),'blue_light':('#416B9B',.05,.3),'seat':('#4A5356',0,.9),'brick':('#936052',0,.89),'brick_light':('#AD7460',0,.88),'brick_dark':('#785048',0,.89),'mortar':('#A49B88',0,.94),'stone':('#9CA5A1',0,.86),'wood':('#4E6861',0,.8),'metal':('#4D5A60',.45,.53),'gold':('#AD9762',.6,.52),'sign':('#345A4D',0,.68),'mountain_near':('#617D7B',0,1),'mountain_far':('#83989C',0,1),'snow':('#DDE6E2',0,1),'accent':('#738E91',0,.78),'fabric_dark':('#39464B',0,.9)}
def dump(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2)+'\n')
def mat(key):
 h,m,r=P[key];srgb=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]);linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4);return PBRMaterial(name=key,baseColorFactor=np.r_[linear,1.],metallicFactor=m,roughnessFactor=r)
def T(p):return tm.transformations.translation_matrix(p)
def mesh(v,f):
 m=tm.Trimesh(vertices=v,faces=f,process=False);m.fix_normals();return m
class Asset:
 def __init__(self,name):self.name=name;self.s=tm.Scene(base_frame='asset_root');self.nodes={};self.sockets=[];self.colliders=[];self.mats=set()
 def node(self,n,p=(0,0,0),parent='asset_root'):
  self.s.graph.update(frame_to=n,frame_from=parent,matrix=T(p));self.nodes[n]={'parent':parent,'translation_m':list(p),'rotation_xyzw':[0,0,0,1]};return n
 def add(self,n,m,k,p=(0,0,0),parent='asset_root'):
  m.visual=TextureVisuals(material=mat(k));self.mats.add(k);self.s.add_geometry(m,node_name=n,geom_name=n,parent_node_name=parent,transform=T(p));return n
 def box(self,n,sz,p,k,parent='asset_root'):return self.add(n,tm.creation.box(extents=sz),k,p,parent)
 def ball(self,n,sz,p,k,parent='asset_root'):
  m=tm.creation.icosphere(subdivisions=1);m.apply_scale(sz);return self.add(n,m,k,p,parent)
 def cyl(self,n,r,h,p,k,parent='asset_root',axis='y',sections=16):
  m=tm.creation.cylinder(radius=r,height=h,sections=sections);m.apply_transform(tm.geometry.align_vectors([0,0,1],{'x':[1,0,0],'y':[0,1,0],'z':[0,0,1]}[axis]));return self.add(n,m,k,p,parent)
 def socket(self,n,p,d,parent='asset_root'):
  self.node(n,p,parent);self.sockets.append({'node':n,'parent':parent,'translation_m':list(p),'rotation_xyzw':[0,0,0,1],'direction_local':list(d)})
 def col(self,n,p,sz,parent='asset_root'):
  self.colliders.append({'id':n,'node':parent,'shape':'box','center_m':list(p),'size_m':list(sz),'rotation_xyzw':[0,0,0,1]})
 def finish(self,rel,id,extra):
  p=A/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(self.s.export(file_type='glb',include_normals=True));s=tm.load(p,force='scene',process=False);b=s.bounds.tolist();meta={'request_id':id,'id_status':'proposed for lead approval','version':'0.3','status':'delivered_offline_tested_pending_integration','path':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'units':'metre','up_axis':'+Y','forward_axis':'+Z','origin':'ground center' if not extra.get('attachment_space') else 'bone-local attachment origin','bounds_m':b,'triangles':sum(len(s.geometry[g].faces) for n in s.graph.nodes_geometry for _,g in [s.graph.get(n)]),'materials':sorted(self.mats),'node_transforms':self.nodes,'sockets':self.sockets,'colliders':self.colliders,'provenance':'Original procedural geometry authored for STICKMAN: VANCOUVER; no external geometry, texture, logo or brand assets. Intended for project commercial redistribution.','compatibility':'glTF 2.0, contract v0.3; art-side metadata proposal, no engine changes','lod_intent':'Single low-poly LOD0; runtime LOD policy lead-owned','known_limitations':['Offline importer only; runtime material, physics, interaction, performance and creative approval pending'],**extra};dump(p.with_suffix('.delivery.json'),meta);return meta
# Rings in X/Y at longitudinal Z. Chamfered body cross section.
def loft(a,n,rings,k,parent='asset_root'):
 v=[]
 for z,w,lo,hi in rings:
  bevel=min(.08,(hi-lo)*.25);v.extend([(-w*.86,lo,z),(w*.86,lo,z),(w,lo+bevel,z),(w,hi-bevel,z),(w*.82,hi,z),(-w*.82,hi,z),(-w,hi-bevel,z),(-w,lo+bevel,z)])
 f=[]
 for i in range(len(rings)-1):
  for j in range(8):u=i*8+j;v1=i*8+(j+1)%8;w1=v1+8;w2=u+8;f.extend([[u,v1,w1],[u,w1,w2]])
 for start in (0,8*(len(rings)-1)):
  for j in range(1,7):f.append([start,start+j,start+j+1])
 a.add(n,mesh(v,f),k,parent=parent)
def panel(a,n,points,k,parent='asset_root',thickness=.018):
 pts=np.asarray(points,float);normal=np.cross(pts[1]-pts[0],pts[2]-pts[0]);normal/=np.linalg.norm(normal);v=np.vstack([pts+normal*thickness/2,pts-normal*thickness/2]);l=len(pts);f=[]
 for i in range(1,l-1):f.extend([[0,i,i+1],[l,l+i+1,l+i]])
 for i in range(l):j=(i+1)%l;f.extend([[i,j,l+j],[i,l+j,l+i]])
 return a.add(n,mesh(v,f),k,parent=parent)
def vehicle(name,L,W,H,wb,rear_roof,front_roof,bodycolor,police=False):
 P['body_paint']=(bodycolor,.32,.33);a=Asset(name);h=L/2;w=W/2;r=.33 if L>4.3 else .30;zax=wb/2;wx=w-.13;belt=.91 if L>4.3 else .86;roofw=w*.69;rear_glass=rear_roof-.60 if name!='hatchback' else -h+.30;front_glass=front_roof+.68
 # central sill/tub below wheel crowns; low chamfered upper hull with distinct front/rear deck
 loft(a,'underbody',[(-h+.13,w*.72,.20,.57),(-h+.35,w*.76,.19,.61),(h-.35,w*.76,.19,.61),(h-.13,w*.72,.20,.56)],'trim')
 loft(a,'rear_deck',[(-h,w*.83,.52,belt-.12),(-h+.18,w,.56,belt-.04),(rear_glass,w,.55,belt)],'body_paint')
 loft(a,'cabin_floor',[(rear_glass,w*.86,.50,.64),(front_glass,w*.86,.50,.64)],'body_paint')
 loft(a,'front_deck',[(front_glass,w,.55,belt),(h-.15,w,.53,belt-.09),(h,w*.86,.50,belt-.14)],'body_paint')
 # cabin roof not a solid block; front/rear glazing, pillars, roof cap, doors with windows
 loft(a,'roof',[ (rear_roof-.04,roofw*.92,H-.095,H-.015),(rear_roof+.13,roofw,H-.095,H),(front_roof-.12,roofw,H-.095,H),(front_roof+.04,roofw*.94,H-.095,H-.02)],'body_paint')
 for n,z0,z1 in [('windshield',front_glass,front_roof),('rear_window',rear_glass,rear_roof)]:
  panel(a,n,[(-w*.89,belt+.015,z0),(w*.89,belt+.015,z0),(roofw,H-.095,z1),(-roofw,H-.095,z1)],'glass')
 # black dashboard, seats and steering wheel visible when doors open; closed side structure defined by hinged window panels
 a.box('dashboard',(W*.74,.15,.27),(0,belt-.02,front_glass-.20),'trim')
 for x in (-.38,.38):
  a.box('seat_base_'+str(x),(.40,.13,.43),(x,.60,.15),'seat');a.box('seat_back_'+str(x),(.40,.46,.12),(x,.85,-.09),'seat')
 a.cyl('steering_wheel',.15,.035,(.38,.99,front_glass-.42),'trim',axis='z',sections=16)
 for side,s in [('L',1),('R',-1)]:
  # side wheel arch surround: polygon strip from arch crown to belt, body below front/rear deck
  for axle,z in [('front',zax),('rear',-zax)]:
   wp=f'wheel_{axle}_{side}_pivot';a.node(wp,(s*wx,r,z));a.cyl(wp+'_tire',r,.235,(0,0,0),'rubber',wp,'x',20);a.cyl(wp+'_rim',r*.70,.245,(0,0,0),'rim',wp,'x',16);a.cyl(wp+'_hub',r*.27,.255,(0,0,0),'hub',wp,'x',12)
   for i in range(5):
    theta=2*math.pi*i/5;a.ball(wp+f'_lug_{i}',(.012,.022,.022),(s*.131,r*.43*math.cos(theta),r*.43*math.sin(theta)),'hub',wp)
   # fender band outline follows wheel arc, avoids rectangular side silhouette
   for i in range(10):
    t0=math.pi*i/10;t1=math.pi*(i+1)/10;rr=r+.045;ro=r+.10
    pts=[(s*(w+.004),r+rr*math.sin(t0),z+rr*math.cos(t0)),(s*(w+.004),r+rr*math.sin(t1),z+rr*math.cos(t1)),(s*(w+.004),r+ro*math.sin(t1),z+ro*math.cos(t1)),(s*(w+.004),r+ro*math.sin(t0),z+ro*math.cos(t0))];panel(a,f'fender_{axle}_{side}_{i}',pts,'body_paint')
  # hinged door planes from front to back; all dimensions local to pivot
  split=(front_roof+rear_roof)*.49
  for typ,zf,zb,tf,tb in [('front',front_glass-.06,split+.025,front_roof-.055,split+.025),('rear',split-.025,rear_glass+.06,split-.025,rear_roof+.055)]:
   dp=f'door_{typ}_{side}_pivot';pivot=(s*w,belt,zf);a.node(dp,pivot);conv=lambda x,y,z:(x-pivot[0],y-pivot[1],z-pivot[2]);
   # sill plate inset above wheel crown; seam is physical gap in painted overlay
   low=max(.56,2*r+.015)
   panel(a,dp+'_skin',[conv(s*(w+.016),low,zf-.035),conv(s*(w+.016),low,zb+.035),conv(s*(w+.018),belt,zb+.025),conv(s*(w+.018),belt,zf-.025)],'white' if police else 'body_paint',dp,.035)
   panel(a,dp+'_window',[conv(s*w,belt+.018,zf-.015),conv(s*w,belt+.018,zb+.015),conv(s*roofw,H-.10,tb),conv(s*roofw,H-.10,tf)],'glass',dp,.026)
   a.box(dp+'_handle',(.035,.037,.14),conv(s*(w+.043),belt-.085,zb+.16),'trim',dp)
   a.socket('entry_'+typ+'_'+side,(s*(w+.42),0,(zf+zb)/2),(s,0,0));a.col(dp+'_proxy',conv(s*w,(belt+low)/2,(zf+zb)/2),(.06,belt-low,zf-zb),dp)
  # fixed mirror and side skirt
  a.box('mirror_'+side,(.19,.10,.17),(s*(w+.065),belt+.12,front_glass-.12),'trim');a.box('side_sill_'+side,(.10,.12,max(.45,wb-2*r-.18)),(s*(w-.02),.42,0),'body_paint')
  a.box('headlamp_'+side,(.39,.13,.045),(s*w*.58,belt-.20,h+.01),'headlamp');a.box('taillamp_'+side,(.35,.14,.045),(s*w*.62,belt-.17,-h-.01),'tail')
 for z,lab in [(h,'front'),(-h,'rear')]:a.box(lab+'_bumper',(W*.85,.12,.12),(0,.42,z),'trim');a.box(lab+'_plate',(.30,.105,.025),(0,.57,z+(.065 if z>0 else -.065)),'white')
 a.box('front_grille',(W*.39,.19,.034),(0,belt-.24,h+.018),'trim')
 for i in range(5):a.box('grille_bar_'+str(i),(W*.37,.015,.038),(0,belt-.31+i*.035,h+.022),'rim')
 a.socket('driver_seat',(.38,.69,.13),(0,0,1));a.socket('passenger_seat',(-.38,.69,.13),(0,0,1))
 if police:
  a.box('lightbar_base',(.94,.07,.28),(0,H+.035,-.05),'trim');a.box('lightbar_red',(.43,.11,.25),(.23,H+.11,-.05),'red_light');a.box('lightbar_blue',(.43,.11,.25),(-.23,H+.11,-.05),'blue_light');a.socket('lightbar_emitter',(0,H+.17,-.05),(0,1,0))
 a.col('chassis',(0,.48,0),(W*.89,.55,L*.97));a.col('cabin',(0,(H+belt)/2,(front_roof+rear_roof)/2),(W*.68,H-belt,front_roof-rear_roof));
 return a.finish('vehicles/'+name+'.glb','ART-002'+{'sedan':'A','hatchback':'B','police_cruiser':'C'}[name],{'vehicle_type':name,'wheel_radius_m':r,'wheelbase_m':wb,'wheel_spin_axis_local':[1,0,0],'front_steer_axis_local':[0,1,0],'door_hinge_axis_local':[0,1,0],'door_open_sign_by_side':{'L':-1,'R':1},'driver_side':'+X (vehicle left)','nominal_dimensions_m':[W,H,L],'wheel_nodes':[n for n in a.nodes if n.startswith('wheel_')],'door_nodes':[n for n in a.nodes if n.startswith('door_')],'known_limitations':['Opaque stylized glazing; door opening reveals simplified cabin and fixed floor. No damage morphs, runtime handling or physics tested.','Mirrors included in actual bounds. Physics proxy intentionally coarse; gameplay owns mass and constraints.']})
metas=[vehicle('sedan',4.62,1.80,1.44,2.70,-.94,.44,'#526E7D'),vehicle('hatchback',3.92,1.72,1.55,2.48,-1.32,.39,'#A17A51'),vehicle('police_cruiser',4.82,1.88,1.48,2.84,-1.00,.48,'#354650',True)]
# Six actual meshes, bone-local origins; keep existing variant IDs and joint hierarchy. Separate attachment GLBs avoid rig changes.
access=[('backpack','chest','harbour_commuter'),('beanie','head','gastown_regular'),('cap','head','waterfront_runner'),('scarf','neck','rainy_day_shopper'),('crossbody_bag','pelvis','late_shift_worker'),('earmuffs','head','downtown_visitor')]
for name,joint,var in access:
 a=Asset(name)
 if name=='backpack':
  a.box('pack',(.23,.32,.14),(0,-.115,-.13),'accent');a.box('front_pocket',(.18,.15,.045),(0,-.16,-.22),'fabric_dark');a.box('top_flap',(.23,.045,.16),(0,.045,-.13),'fabric_dark')
  for x in (-.085,.085):a.box('strap_'+str(x),(.036,.24,.035),(x,-.09,.075),'fabric_dark')
 elif name=='beanie':a.ball('crown',(.205,.105,.205),(0,.137,0),'accent');a.cyl('ribbed_band',.20,.045,(0,.105,0),'fabric_dark',sections=20);a.ball('pom',(.046,.046,.046),(0,.247,0),'accent')
 elif name=='cap':a.ball('crown',(.205,.09,.205),(0,.14,0),'accent');a.ball('visor',(.14,.016,.145),(0,.092,.20),'fabric_dark')
 elif name=='scarf':a.ball('wrap',(.092,.047,.092),(0,.022,0),'accent');a.box('tail',(.055,.20,.026),(.055,-.085,.085),'accent');a.box('tail_end',(.058,.035,.032),(.055,-.18,.085),'fabric_dark')
 elif name=='crossbody_bag':a.box('bag',(.15,.19,.105),(.145,.065,.065),'accent');a.box('flap',(.15,.06,.12),(.145,.13,.068),'fabric_dark');a.box('buckle',(.04,.032,.012),(.145,.10,.13),'gold')
 else:
  for x in (-.216,.216):a.ball('pad_'+str(x),(.055,.105,.09),(x,.04,0),'accent')
  for i in range(9):t=math.pi*i/8;a.ball('band_'+str(i),(.034,.034,.035),(.218*math.cos(t),.04+.218*math.sin(t),0),'fabric_dark')
 metas.append(a.finish('characters/accessories/'+name+'.glb','ART-002D-'+name,{'attachment_space':'bone_local','attach_joint':joint,'variant_id':var,'material_override_slot':'accent','known_limitations':['Decorative rigid attachment, no additional joints/colliders; no collision or clipping tests in posed runtime.']}))
dump(A/'characters/accessories/variant_accessories.json',{'request_id':'ART-002D','version':'0.3','status':'proposed_additive_adapter','base_rig':'assets/art/characters/stickman_base.glb','base_variants':'assets/art/characters/variants.json','replace_primitive_preview_not_duplicate':True,'attachments':[{'variant_id':v,'accessory_id':n,'attach_joint':j,'path':'assets/art/characters/accessories/'+n+'.glb','local_translation_m':[0,0,0],'local_rotation_xyzw':[0,0,0,1],'local_scale':[1,1,1],'inherit_variant_scale':True,'material_override_slot':'accent'} for n,j,v in access]})
# storefront and waterfront modules as independent GLBs with origin at ground and a real door opening.
a=Asset('gastown_storefront');W=5.6;h=3.7
for n,x,w in [('left_pier',-2.38,.84),('right_pier',2.38,.84),('central_pier',.58,.26)]:
 a.box(n,(w,h,.32),(x,h/2,0),'brick');a.col(n,(x,h/2,0),(w,h,.32))
 for i in range(14):a.box(n+'_joint_'+str(i),(w,.015,.012),(x,.13+i*.255,.167),'mortar')
 for i in range(14):
  for j in (-1,1):
   if w>.5:a.box(n+'_vertical_'+str(i)+'_'+str(j),(.012,.24,.013),(x+j*.16+(i%2)*.08,.245+i*.255,.17),'mortar')
for n,y,hh,k in [('lintel',3.25,.90,'brick'),('cornice',3.65,.14,'stone')]:a.box(n,(W,hh,.38),(0,y,0),k);a.col(n,(0,y,0),(W,hh,.38))
a.box('fascia',(4.05,.36,.10),(0,3.0,.25),'wood');a.box('window_sill',(2.35,.25,.34),(-.73,.30,0),'stone');a.col('window_sill',(-.73,.30,0),(2.35,.25,.34));a.box('window_glazing',(2.30,2.35,.045),(-.73,1.56,.07),'glass');a.col('window_glazing',(-.73,1.56,.07),(2.30,2.35,.09))
for x in (-1.88,-.73,.42):a.box('window_mullion_'+str(x),(.08,2.35,.13),(x,1.56,.10),'wood')
for y in (.43,1.65,2.73):a.box('window_rail_'+str(y),(2.3,.075,.13),(-.73,y,.10),'wood')
a.node('door_pivot',(0.76,0,.12));a.box('door_frame',(.065,2.65,.12),(0,.0+1.325,0),'wood','door_pivot');a.box('door_leaf',(1.11,2.62,.085),(.57,1.31,0),'wood','door_pivot');a.box('door_glazing',(.82,1.53,.02),(.57,1.69,.052),'glass','door_pivot');a.box('door_kickplate',(.92,.29,.02),(.57,.27,.052),'gold','door_pivot');a.box('door_handle',(.08,.12,.11),(1.01,1.05,.09),'gold','door_pivot');a.col('door_leaf',(.57,1.31,0),(1.11,2.62,.09),'door_pivot');a.socket('door_interact',(1.35,0,.82),(0,0,1));a.socket('door_threshold',(1.35,0,0),(0,0,1));metas.append(a.finish('world/gastown_storefront_v2.glb','ART-002E',{'door_hinge_axis_local':[0,1,0],'door_open_sign':-1,'known_limitations':['Facade module only; lead places interior, back walls and runtime door collision. Window glass is opaque stylized material.']}))
# ground-origin reusable modules separated by file, not a placed map
for name in ['curb_v2','waterfront_bench','waterfront_railing','street_sign_v2','cordova_sign','granville_sign','mountain_silhouette']:
 a=Asset(name)
 if name=='curb_v2':a.box('curb',(2,.16,.28),(0,.08,0),'stone');a.box('gutter',(2,.035,.25),(0,.0175,.23),'metal');a.col('curb',(0,.08,0),(2,.16,.28))
 elif name=='waterfront_bench':
  for x in (-.7,.7):a.box('leg_'+str(x),(.10,.44,.42),(x,.22,0),'metal');a.box('backpost_'+str(x),(.07,.52,.07),(x,.68,-.2),'metal')
  for i in range(4):a.box('seat_slat_'+str(i),(1.65,.07,.10),(0,.45,-.165+i*.11),'wood')
  for i in range(3):a.box('back_slat_'+str(i),(1.65,.10,.055),(0,.60+i*.12,-.20),'wood')
  a.col('bench',(0,.45,0),(1.7,.9,.5));a.socket('sit_reference',(0,.48,.03),(0,0,1))
 elif name=='waterfront_railing':
  for x in (-1,0,1):a.cyl('post_'+str(x),.045,1.05,(x,.525,0),'metal');a.box('base_'+str(x),(.14,.05,.14),(x,.025,0),'metal')
  for y in (.30,.64,1.05):a.box('rail_'+str(y),(2.1,.045,.06),(0,y,0),'metal')
  a.col('barrier',(0,.53,0),(2.1,1.06,.12))
 elif name in ('street_sign_v2','cordova_sign','granville_sign'):
  a.cyl('pole',.045,2.8,(0,1.4,0),'metal');a.box('sign_board',(.92,.24,.06),(0,2.55,0),'sign');a.box('sign_border',(.88,.20,.012),(0,2.55,.035),'white');a.box('sign_inset',(.85,.17,.014),(0,2.55,.043),'sign');a.col('pole',(0,1.4,0),(.09,2.8,.09));a.socket('sign_text_anchor',(0,2.55,.055),(0,0,1))
  glyph={'W':['101','101','101','111','101'],'A':['010','101','111','101','101'],'T':['111','010','010','010','010'],'E':['111','100','110','100','111'],'R':['110','101','110','101','101'],'S':['111','100','111','001','111'],'C':['111','100','100','100','111'],'O':['111','101','101','101','111'],'D':['110','101','101','101','110'],'V':['101','101','101','101','010'],'G':['111','100','101','101','111'],'N':['101','111','111','111','101'],'I':['111','010','010','010','111'],'L':['100','100','100','100','111'],' ':['000']*5}
  word={'street_sign_v2':'WATER ST','cordova_sign':'CORDOVA ST','granville_sign':'GRANVILLE'}[name];step=min(.028,.80/(len(word)*4));parts=[]
  for j,ch in enumerate(word):
   for row,line in enumerate(glyph[ch]):
    for col,bit in enumerate(line):
     if bit=='1':
      m=tm.creation.box(extents=(step*.94,step*.94,.006));m.apply_translation(((j*4+col-(len(word)*4-2)/2)*step,2.55+(2-row)*step,.056));parts.append(m)
  a.add('street_lettering',tm.util.concatenate(parts),'white')
 else:
  # 2 low-poly folded ridge strips; no terrain collision, backdrop only, original stylized silhouette
  for i,(z,heights,k) in enumerate([(0,[0,90,240,160,420,270,330,120,0],'mountain_near'),(-180,[0,180,310,245,520,390,450,210,0],'mountain_far')]):
   xs=np.linspace(-600,600,len(heights));v=[];f=[]
   for x,y in zip(xs,heights):v.extend([(x,0,z+55),(x,y,z),(x,0,z-55)])
   for j in range(len(xs)-1):q=3*j;f.extend([[q,q+3,q+1],[q+1,q+3,q+4],[q+1,q+4,q+2],[q+2,q+4,q+5]])
   a.add('ridge_'+str(i),mesh(v,f),k)
 metas.append(a.finish('world/'+name+'.glb','ART-002F-'+name,{'known_limitations':['Backdrop only; intentionally no collider or terrain/navigation geometry.'] if name=='mountain_silhouette' else ['Independent module; placement and interaction runtime lead-owned.','Geometric lettering; text anchor also provided.'] if name=='street_sign_v2' else ['Independent module; runtime placement and collision pending.']}))
dump(D/'manifest.json',{'request_id':'ART-002','contract_version':'0.3','source_issue':6,'milestone_issue':8,'status':'delivered_offline_tested_pending_integration','asset_ids_proposed':True,'assets':metas,'notes':['No changes to existing ART-001 assets, shared contracts or engine.','Proposed IDs not registered until lead approves.','Reference combat poses omitted: no approved pose schema; lead owns timing and physics.']})
