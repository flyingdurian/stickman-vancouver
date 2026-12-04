"""ART-006 original art bake. python build.py <dependency repo root> <output root>.
Requires ART-001, ART-005 source and Python numpy/scipy/trimesh. No engine code.
"""
import sys,pathlib,json,hashlib,math,copy
from pathlib import Path
D=Path(sys.argv[1]).resolve(); O=Path(sys.argv[2]).resolve(); A=O/'assets/art'; E=A/'_delivery/ART-006'; M=A/'characters/motion'; F=A/'characters/injury'; V=A/'effects/ART-006'
for d in (E,M,F,V):d.mkdir(parents=True,exist_ok=True)
base=D/'assets/art/characters/stickman_base.glb'; prev=D/'assets/art/characters/motion/ART-005_motion.json'; source=D/'assets/art/_delivery/ART-005/build.py'
assert hashlib.sha1(b'blob '+str(len(source.read_bytes())).encode()+b'\0'+source.read_bytes()).hexdigest()=='d23bbe292c04671ee699163e83a1f53ad4d3bd25'
assert hashlib.sha256(prev.read_bytes()).hexdigest()=='ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a'
old=json.loads(prev.read_text()); original_argv=sys.argv; sys.argv=['build.py',str(base),str(O)]
# Reuse the exact original pose solver without executing the previous delivery's bake.
exec(compile(source.read_text().split('ready_a=ready.copy()')[0].replace("'assets/art/_delivery/ART-005'","'assets/art/_delivery/ART-006'"),str(source),'exec')); sys.argv=original_argv
# Kick controls are animation-space targets for fictional stickman rigs, not physical combat instructions.
def k(p,rf,*,pitch=0,pr=(5,-8,3),sp=(4,9,-2),ch=(2,6,-1),lh=(.13,-.09,.29),rh=(-.17,-.15,.25),rd=(0,0,1)):
 return control(p=p,pr=pr,sp=sp,ch=ch,ne=(-4,-6,0),he=(-4,-2,0),lh=lh,rh=rh,rd=rd,lf=(.18,0,.15),rf=rf,rp=pitch)
stand=[(0,ready),(.10,k((.095,.755,-.055),(-.18,0,-.17),pr=(2,-12,7),sp=(0,10,-7))),(.22,k((.15,.76,.025),(-.14,.37,.18),pitch=-23,pr=(-9,-14,8),sp=(-5,9,-6),lh=(.19,-.10,.20),rh=(-.24,-.12,.11))),(.31,k((.16,.75,.10),(-.12,.62,.60),pitch=-12,pr=(-14,2,8),sp=(-8,4,-5),lh=(.24,-.18,.15),rh=(-.24,-.20,.02))),(.39,k((.15,.74,.09),(-.14,.41,.48),pitch=-12,pr=(-8,6,8),sp=(-3,0,-5))),(.50,k((.12,.745,.025),(-.16,.13,.05),pitch=10,pr=(5,-8,6))),(.64,k((.065,.77,-.015),(-.18,0,-.17))),(.76,ready)]
ground=[(0,ready),(.12,k((.11,.75,.025),(-.18,0,-.17),pr=(8,-10,7),sp=(6,4,-5))),(.25,k((.15,.765,.08),(-.14,.46,.32),pitch=8,pr=(-4,-10,8),sp=(3,4,-7),lh=(.18,-.16,.26),rh=(-.26,-.12,.08))),(.36,k((.14,.67,.10),(-.15,.045,.47),pitch=12,pr=(19,5,8),sp=(12,2,-6),lh=(.22,-.23,.23),rh=(-.27,-.22,.13))),(.43,k((.14,.66,.10),(-.15,.035,.47),pitch=8,pr=(22,8,8),sp=(12,2,-6))),(.56,k((.13,.72,.05),(-.15,.20,.22),pitch=-6,pr=(9,-6,7))),(.72,k((.07,.77,-.02),(-.18,0,-.17))),(.86,ready)]
down=[(0,ready),(.13,control(p=(.01,.75,-.05),pr=(-6,-18,0),sp=(-8,-10,0),ch=(-5,-5,0),rh=(-.21,.28,-.05),rd=(0,.9,-.45),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.25,control(p=(.03,.66,.055),pr=(25,8,2),sp=(25,8,-1),ch=(15,6,-1),he=(-25,-8,0),lh=(.16,-.18,.19),rh=(-.10,-.25,.32),rd=(0,-.65,.75),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.36,control(p=(.045,.54,.085),pr=(36,17,2),sp=(25,10,-2),ch=(12,5,-2),he=(-27,-12,0),lh=(.15,-.28,.14),rh=(-.10,-.42,.16),rd=(0,-.95,.31),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.43,control(p=(.045,.56,.08),pr=(32,20,2),sp=(25,12,-1),ch=(8,6,-2),he=(-25,-12,0),lh=(.16,-.23,.16),rh=(.04,-.40,.12),rd=(.1,-.98,.12),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.57,control(p=(.04,.70,.035),pr=(14,6,3),sp=(10,6,-2),ch=(6,5,-1),rh=(-.16,-.22,.22),lf=(.18,0,.15),rf=(-.18,0,-.17))),(.78,ready)]
# asymmetrical stride: shorter healthy support transfer to injured side, prolonged healthy stance,
# reduced injured foot clearance; virtual forward root at constant reference speed.
def limp(t,inj):
 d=1.20; speed=.82; ph=(t/d)%1; a=2*math.pi*ph; side=1 if inj=='L' else -1
 # phase 0 for injured leg, healthy side planted after .36 cycles, overlaps both transitions.
 p=(side*(-.035-.035*math.cos(a)),.735-.021*math.cos(2*a)+.013*math.sin(a),.018*math.sin(a)); pr=(7,side*5*math.sin(a),side*(-5-3*math.cos(a)));sp=(5,-pr[1]*.6,-pr[2]*.6);ch=(1,-pr[1]*.3,-pr[2]*.3)
 def f(q,s,injured):
  stance=.43 if injured else .70; v=speed*d;ext=v*stance/2
  if q<stance:return (s*.15,0,ext-v*q),0
  u=(q-stance)/(1-stance);L=1-stance;z=(2*u**3-3*u*u+1)*(-ext)+(u**3-2*u*u+u)*(-v*L)+(-2*u**3+3*u*u)*ext+(u**3-u*u)*(-v*L)
  return (s*.15,(.045 if injured else .115)*math.sin(math.pi*u)**2,z),(5 if injured else 14)*math.sin(2*math.pi*u)*math.sin(math.pi*u)
 lf,lp=f(ph if inj=='L' else (ph+.64)%1,1,inj=='L');rf,rp=f(ph if inj=='R' else (ph+.64)%1,-1,inj=='R'); arm=.10*math.cos(a)*side
 return control(p,pr,sp,ch,(0,0,0),(-4,0,side*2),(.13,-.32,-arm+.12),(-.13,-.32,arm+.12),(0,0,1),(0,0,1),lf,rf,lp,rp)
def markers(w,cs,cp,ce,ft,ready_t):return {'anticipation_start':0,'windup_end':w,'forward_stroke_start':w,'contact_start':cs,'contact_peak':cp,'contact_end':ce,'follow_through':ft,'recovery_start':ft,'ready':ready_t}
spec=[('standing_kick',.76,False,lambda t:interp(stand,t),markers(.22,.275,.31,.37,.39,.76),'foot_R',[0,-.047,.17]),('grounded_kick',.86,False,lambda t:interp(ground,t),markers(.25,.325,.36,.415,.43,.86),'foot_R',[0,-.09,.065]),('grounded_strike',.78,False,lambda t:interp(down,t),markers(.13,.285,.36,.415,.43,.78),'hand_R',[0,0,.27])]
for s in ['L','R']:spec.append(('limp_'+s,1.2,True,lambda t,s=s:limp(t,s),{'loop_start':0,'injured_plant':0,'healthy_plant':.432,'injured_liftoff':.516,'healthy_liftoff':.072,'loop_end':1.2},None,None))
clips=[]; metrics={}; print('baking')
for name,d,loop,fn,m,j,offset in spec:
 times=sorted(set([round(t,6) for t in np.arange(0,d,1/30)]+[d]+list(m.values()))); frames=[]; points=[]; prevq=None; min_y=10; err=0; maxclamp=0
 for t in times:
  c=fn(t);tr,q,gp,gr,clamp=pose(c)
  if prevq is not None:q=np.where((np.sum(prevq*q,axis=1)<0)[:,None],-q,q)
  prevq=q.copy(); vv=np.concatenate(skin(gp,gr));min_y=min(min_y,float(vv[:,1].min()));maxclamp=max(maxclamp,*clamp)
  feet=[float((gr[x].apply(shoe[x])+gp[x])[:,1].min()) for x in [14,17]];err=max(err,abs(feet[0]-c[31]),abs(feet[1]-c[34]));frames.append({'t':t,'p':np.round(tr[1],6).tolist(),'q':np.round(q,7).tolist()})
  if j:idx=I[j];points.append([t,*np.round(gp[idx],6),*np.round(gp[idx]+gr[idx].apply(offset),6)])
 clip={'id':name,'duration_s':d,'loop':loop,'markers_s':m,'frames':frames}
 if j:clip['contact_trajectory']={'space':'rig_root','joint':j,'contact_offset_joint_local_m':offset,'columns':['time_s','joint_x','joint_y','joint_z','tip_x','tip_y','tip_z'],'samples':points,'intent':'visual timing only; actual swept shape, target eligibility, and damage owned by runtime'}
 if loop:clip['locomotion']={'reference_speed_mps':.82,'stride_distance_m':.984,'injured_side':name[-1],'stance_fraction_by_role':{'injured':.43,'healthy':.70},'foot_phase_offsets_cycles':{'foot_L':0 if name[-1]=='L' else .64,'foot_R':0 if name[-1]=='R' else .64},'plant_convention':'virtual root advances at reference speed; planted sole moves backward at matching speed'}
 clips.append(clip);metrics[name]={'frames':len(frames),'minimum_skin_y_m':min_y,'max_sole_target_error_m':err,'max_ik_target_clamp_m':maxclamp};print(name,metrics[name])
pack={k:copy.deepcopy(old[k]) for k in ['source_rig','sample_rate_nominal_hz','encoding']};pack.update(request_id='ART-006A',id_status='proposed',version='0.3',status='delivered_offline_tested_pending_integration',provenance='Original authored key poses and deterministic IK bake for STICKMAN: VANCOUVER, extending ART-005; no external clips.',clips=clips,source_motion_sha256='ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a');pack['encoding']['contact']='Timing hints, local point and rig-root samples; no damage authority.'
(M/'ART-006_motion.json').write_text(json.dumps(pack,separators=(',',':'),allow_nan=False)+'\n');(E/'authoring_metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
# Surface-following mesh patches: facial marks lie on cheeks outside ART-004 expression features.
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
import struct

def mesh(vertices,faces,name,color):
 m=trimesh.Trimesh(vertices=vertices,faces=faces,process=False);m.visual=TextureVisuals(material=PBRMaterial(name=name,baseColorFactor=color,metallicFactor=0.,roughnessFactor=.86,doubleSided=True));return m
# oval patches are curved on sphere or capsule surface, not floating planes.
def oval(cx,cy,rx,ry,zfn,name,color,angle=0):
 a=np.linspace(0,2*np.pi,24,endpoint=False);pts=np.array([[0,0]]+[[r*rx*np.cos(t),r*ry*np.sin(t)] for r in (.25,.50,.75,1.) for t in a]);rot=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]]);pts=pts@rot.T+[cx,cy];v=[[x,y,zfn(x,y)] for x,y in pts];f=[[0,i+1,(i+1)%24+1] for i in range(24)]
 for r in range(3):
  for i in range(24):
   j=(i+1)%24;u=1+r*24;w=u+24;f.extend([[u+i,w+i,w+j],[u+i,w+j,u+j]])
 return mesh(v,f,name,color)
def export(name,parts):
 sc=trimesh.Scene();sc.graph.update(frame_to='asset_root',frame_from=sc.graph.base_frame,matrix=np.eye(4));
 for nm,m in parts:sc.add_geometry(m,node_name=nm,geom_name=nm,parent_node_name='asset_root')
 path=F/(name+'.glb');path.write_bytes(sc.export(file_type='glb'));return path
# Source head radius .23; ART-004 face cover extends forward. Outer cheek patches sit just above sphere.
headz=lambda x,y:math.sqrt(max(.001,.23**2-x*x-y*y))+.003
# Envelope across the six original ART-004 expression covers; alternate base-only mesh avoids floating on bare head.
covers=[]
for f in sorted((D/'assets/art/characters/expressions').glob('*.glb')):
 meta=json.loads(f.with_suffix('.delivery.json').read_text()); assert hashlib.sha256(f.read_bytes()).hexdigest()==meta['sha256']; scene=trimesh.load(f,force='scene'); T,gid=scene.graph.get('face_cover'); m=scene.geometry[gid]; covers.append(trimesh.transform_points(m.vertices,T)[m.faces])
assert len(covers)==6
cv=np.concatenate(covers); x0=cv[:,0,:2]; d1=cv[:,1,:2]-x0; d2=cv[:,2,:2]-x0; det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]; ok=abs(det)>1e-10
cv=cv[ok];x0=x0[ok];d1=d1[ok];d2=d2[ok];det=det[ok]
def coverz(x,y):
 q=np.array([x,y])-x0; u=(q[:,0]*d2[:,1]-q[:,1]*d2[:,0])/det; v=(d1[:,0]*q[:,1]-d1[:,1]*q[:,0])/det; mask=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8); zs=cv[:,0,2]+u*(cv[:,1,2]-cv[:,0,2])+v*(cv[:,2,2]-cv[:,0,2]);return max(headz(x,y),float(zs[mask].max())+.003 if mask.any() else -1)
for nm,zfn in [('face_marks',headz),('face_marks_expression',coverz)]:
 bruise=oval(.137,-.065,.030,.026,zfn,'bruise_plum',[.24,.12,.28,1],-.28)
 cut=oval(-.137,-.09,.028,.009,zfn,'scratch_rose',[.47,.20,.20,1],.45)
 export(nm,[('cheek_bruise',bruise),('cheek_scuff',cut)])
# Trace the actual source chest surface to avoid floating near its rounded edges.
ct=np.concatenate([v[f[(ix[f]==I['chest']).all(1)]] for v,ix,f,_ in meshes]);ca=ct[:,0,:2];cd=ct[:,1,:2]-ca;ce=ct[:,2,:2]-ca;dd=cd[:,0]*ce[:,1]-cd[:,1]*ce[:,0];ok=abs(dd)>1e-12;ct=ct[ok];ca=ca[ok];cd=cd[ok];ce=ce[ok];dd=dd[ok]
def chestz(x,y):
 v=np.array([x,y])-ca;u=(v[:,0]*ce[:,1]-v[:,1]*ce[:,0])/dd;w=(cd[:,0]*v[:,1]-cd[:,1]*v[:,0])/dd;mask=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7);z=ct[:,0,2]+u*(ct[:,1,2]-ct[:,0,2])+w*(ct[:,2,2]-ct[:,0,2]);assert mask.any();return float(z[mask].max())+.003
export('torso_scuff',[('scuff_dark',oval(.07,-.018,.044,.025,chestz,'scuff_dark',[.20,.17,.22,1],-.40)),('scuff_light',oval(.067,-.019,.03,.007,lambda x,y:chestz(x,y)+.001,'scuff_light',[.48,.33,.32,1],.40))])
# centered sleeve/shin capsule patch: local +Z mark at chosen bone-local y. use transform for attachment per region.
export('limb_scuff',[('limb_bruise',oval(0,0,.022,.037,lambda x,y:math.sqrt(max(.00001,.036**2-x*x))+.004,'bruise_plum',[.24,.12,.28,1],.25)),('limb_scuff',oval(.002,0,.014,.006,lambda x,y:math.sqrt(max(.00001,.036**2-x*x))+.005,'scuff_rose',[.51,.27,.25,1],-.6))])
# Bone-local mark mapping, no hit detection and no inventory authority. Levels are visibility choices only.
rigsha=old['source_rig']['sha256']; injury_prefix='assets/art/characters/injury/'
def mark(asset,bone,offset=(0,0,0),scale=(1,1,1),nodes=None):return {'asset':injury_prefix+asset+'.glb','joint':bone,'translation_m':list(offset),'rotation_xyzw':[0,0,0,1],'scale':list(scale),'inherit_uniform_actor_scale':True,'nodes_low_to_high':nodes or ['limb_bruise','limb_scuff']}
regions={'head':mark('face_marks','head',nodes=['cheek_bruise','cheek_scuff']),'torso':mark('torso_scuff','chest',nodes=['scuff_dark','scuff_light'])}
regions['head']['expression_cover_asset']=injury_prefix+'face_marks_expression.glb'
for side,sgn in [('L',1),('R',-1)]:
 regions['arm_'+side]=mark('limb_scuff','forearm_'+side,(sgn*.065,-.1,-.002))
 regions['arm_'+side]['rotation_xyzw']=R.from_euler('z',sgn*math.atan2(.13,.2)).as_quat().tolist()
 regions['leg_'+side]=mark('limb_scuff','shin_'+side,(sgn*.002,-.155,.003))
 regions['leg_'+side]['rotation_xyzw']=R.from_euler('z',sgn*math.atan2(.005,.365)).as_quat().tolist()
gear=[]
for f in sorted((D/'assets/art/characters/equipment').glob('*.delivery.json')):
 d=json.loads(f.read_text()); p=D/d['path']; assert hashlib.sha256(p.read_bytes()).hexdigest()==d['sha256']; gear.append({'asset':d['path'],'sha256':d['sha256'],'slot':d['proposed_slot'],'attachment':d['attachment'],'detach_transform':'capture actual posed bone world transform times existing attachment local transform, preserving actor scale; remove/hide the same worn instance, then use a visual-only detached instance; no new collectible copy'})
inj={'request_id':'ART-006B-map','version':'0.3','id_status':'proposed; region/feedback names agreed on #52, lead adapter pending','source_rig_sha256':rigsha,'units':'metre','space':'bone-local, +Y up, +Z forward','regions':regions,'aggregate_queries':{'arms':['arm_L','arm_R'],'legs':['leg_L','leg_R']},'level_visibility':{'0':{'nodes':0,'opacity':0},'1':{'nodes':1,'opacity':1,'material_variant':'low'},'2':{'nodes':2,'opacity':1,'material_variant':'base'},'3':{'nodes':2,'opacity':1,'material_variant':'deep'}},'material_variants_linear_rgb_multiplier':{'low':[1.28,1.22,1.18],'base':[1,1,1],'deep':[.7,.68,.75]},'limp_clip_by_confirmed_side':{'L':'limp_L','R':'limp_R'},'notes':['level values 0..3 are gameplay-owned confirmed visual inputs, not injury thresholds','use one face asset only (base or expression cover)','occluded by gear is acceptable; do not create marks over armor; use verified attachment hierarchy','if both legs affected lead/gameplay selects stronger side or blends; no additive stacking or speed rule here','material variation per instance; clamp channels to [0,1]','mild blood is a separate optional effect, off by default, never changes damage'], 'gear_detachment':gear,'reset_guidance':'remove marks and transient effects when confirmed injury state clears; reattach suppressed owned wearables on encounter reset, subject to authoritative inventory state; no item spawn/reward'}
(F/'ART-006_injury_map.json').write_text(json.dumps(inj,indent=2)+'\n')
# Original deterministic presentation kit. All geometry is described in local XY impact plane,
# normal +Z; scale relative to metres. Runtime may draw instanced lines/quads; no shaders required.
# Explicit position/size/alpha curves, no RNG or engine policy.
def curve(*keys):return [list(k) for k in keys]
def ring(color,r0,r1,end,width=.018):return {'shape':'ring','segments':20,'rgba_srgb':color,'radius_m':curve((0,r0),(end,r1)),'width_m':width,'alpha':curve((0,.92),(end*.45,.72),(end,0)),'lifetime_s':end}
def spark(color,count,extent,end,phase=0):
 arr=[]
 for i in range(count):
  a=2*math.pi*(i+.0)/count+phase;d=extent*(.70+.30*((i*7)%5)/4); x,y=d*math.cos(a),d*math.sin(a);arr.append({'from_m':[round(.045*math.cos(a),5),round(.045*math.sin(a),5),0],'to_m':[round(x,5),round(y,5),round(.03*((i%3)-1),5)],'length_m':round(.06+((i*3)%4)*.018,4)})
 return {'shape':'spark_streaks','rgba_srgb':color,'instances':arr,'travel_fraction':curve((0,0),(end*.55,.8),(end,1)),'alpha':curve((0,1),(end*.48,.92),(end,0)),'width_m':.014,'lifetime_s':end}
def bolt(color,end):
 paths=[]
 for i in range(3):
  a=2*math.pi*i/3+.25; R2=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]);points=np.array([[.04,0],[.13,.045],[.18,-.033],[.29,.055],[.37,.0],[.46,.075]])@R2.T;paths.append([[round(float(x),5),round(float(y),5),.025] for x,y in points])
 return {'shape':'lightning_polylines','rgba_srgb':color,'paths_m':paths,'width_m':.018,'alpha':curve((0,0),(.035,1),(.095,.85),(end,0)),'lifetime_s':end}
def glyph(shape,color,size,end):return {'shape':shape,'rgba_srgb':color,'size_m':curve((0,size*.50),(.06,size),(end,size*1.15)),'alpha':curve((0,1),(.07,.95),(end,0)),'lifetime_s':end}
fx={'hit':{'role':'base positive contact','layers':[ring('#FFF0D0',.05,.25,.18),spark('#FFD797',6,.34,.19)]},'critical':{'role':'overlay only when critical confirmed; may co-occur with effective/resisted','layers':[bolt('#91E8FF',.23),spark('#FFF1A4',8,.49,.24,.17),ring('#FBE06D',.09,.47,.23,.022)]},'effective':{'role':'overlay for confirmed effective outcome','layers':[glyph('double_chevron_out','#F7BB63',.36,.25),ring('#F7BB63',.12,.35,.25)]},'resisted':{'role':'confirmed nonzero mitigated hit, retain base hit','layers':[glyph('shield_arc','#82B9D1',.26,.23),spark('#A9CAD8',3,.18,.15)]},'immune':{'role':'explicit confirmed immunity with zero damage; never base positive hit for this outcome','layers':[glyph('crossed_ring','#C3CBE0',.34,.32),ring('#B9C5E1',.11,.29,.30)]},'stagger_resisted':{'role':'independent poise outcome, may co-occur with positive damage','layers':[glyph('anchor_bars','#B4B7F5',.29,.28)]},'bleed':{'role':'optional mild stylized red flecks, only if confirmed bleed and enabled; default off','requires_visual_setting':'stylized_blood','layers':[spark('#A94755',4,.15,.18,.4)]},'gear_detached':{'role':'confirmed cosmetic suppression only','layers':[ring('#BFE8EC',.06,.22,.23),spark('#FFF4D5',4,.27,.20)]}}
# Glyph points are explicit normalized XY paths; origin contact point; polyline drawing.
glyphs={'double_chevron_out':[[[-.15,-.40],[.18,0],[-.15,.40]],[[.16,-.40],[.49,0],[.16,.40]]],'shield_arc':[[[-.5,.28],[0,.48],[.5,.28],[.4,-.18],[0,-.5],[-.4,-.18],[-.5,.28]]],'crossed_ring':[[[-.36,-.36],[.36,.36]],[[-.36,.36],[.36,-.36]]], 'anchor_bars':[[[-.45,.32],[.45,.32]],[[-.45,-.32],[.45,-.32]],[[0,-.32],[0,.32]]]}
fxpack={'request_id':'ART-006C','version':'0.3','id_status':'proposed art metadata; keys agreed on #52','units':'metres, seconds','space':'local impact plane +XY, normal +Z; orient to confirmed contact normal or camera for UI-facing presentation','color_encoding':'sRGB hex; convert to renderer color space','interpolation':'piecewise linear between numeric keys; no looping, free on lifetime end','glyph_normalized_xy_paths':glyphs,'presets':fx,'settings_defaults':{'stylized_blood':False,'reduced_flash':True},'reduced_flash_guidance':'no full-screen flashes or repeated strobing; keep effects localized; use constant opacity .65 then fade in reduced mode, no repeated lightning pulses','composition':'positive damage always hit, plus confirmed critical/effective/resisted and independent stagger_resisted; immune replaces hit only for explicit zero-damage immunity; guard metadata remains separate; no fake numbers, labels or outcome selection; consume confirmed events once','suggested_budget':{'max_concurrent_contact_effects':8,'max_live_spark_streaks':96,'max_lightning_paths_per_critical':3,'max_lifetime_s':.32,'overflow':'drop optional sparks first; preserve clear base contact feedback; engine owns pool and budgets'},'provenance':'Original parametric geometry and curves, JRPG-inspired visual language without copied assets, intended project commercial redistribution.'}
(V/'impact_presets.json').write_text(json.dumps(fxpack,indent=2)+'\n')
