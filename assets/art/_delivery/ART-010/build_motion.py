"""ART-010 actual authored motion data, source ART005 exact rig/IK. Run prior_repo output_repo."""
import sys,json,hashlib,copy,math
from pathlib import Path
import numpy as np
D=Path(sys.argv[1]);O=Path(sys.argv[2]);E=O/'assets/art/_delivery/ART-010';A=O/'assets/art/characters/motion/ART-010';A.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();source=D/'assets/art/_delivery/ART-005/build.py';base=D/'assets/art/characters/stickman_base.glb';paths=[D/f'assets/art/characters/motion/ART-00{i}_motion.json' for i in [5,6,7]]+[D/'assets/art/characters/motion/ART-009/ART-009_motion.json'];packs=[json.loads(p.read_text()) for p in paths];old=packs[0];assert sha(base)==old['source_rig']['sha256'];assert sha(paths[0])=='ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a';assert sha(paths[2])=='5d948f8e66018ae8bd769abd905533b150b46dd9ef2c5a482a028cc56d69361f';prior={c['id']:c for p in packs for c in p['clips']}
argv=sys.argv;sys.argv=['build.py',str(base),str(O)];exec(compile(source.read_text().split('ready_a=ready.copy()')[0].replace("'assets/art/_delivery/ART-005'","'assets/art/_delivery/ART-010'"),str(source),'exec'));sys.argv=argv
# helper for deliberate weight shifts and contact silhouette. All coordinates art-space metres.
def C(p=(.025,.785,-.025),pr=(5,-8,3),sp=(4,9,-2),ch=(2,6,-1),lh=(.13,-.09,.29),rh=(-.17,-.15,.25),ld=(0,0,1),rd=(0,0,1),lf=(.18,0,.15),rf=(-.18,0,-.17),lp=0,rp=0,he=(-4,-2,0)):
 return control(p=p,pr=pr,sp=sp,ch=ch,ne=(-4,-6,0),he=he,lh=lh,rh=rh,ld=ld,rd=rd,lf=lf,rf=rf,lp=lp,rp=rp)
def smooth(t,a,b):u=np.clip((t-a)/(b-a),0,1);return float(u*u*(3-2*u))
def zero(t):return np.zeros(3)
def marker(d,a,b,c,rec,chain=None,**extra):return dict(anticipation_start=0,contact_start=a,contact_peak=b,contact_end=c,follow_through=c,recovery_start=rec,chain_open=chain if chain is not None else rec,ready=d,**extra)
def fk(f):
 q=np.array(f['q']);t=rest.copy();t[1]=f['p'];gp=np.zeros((18,3));gr=[]
 for i,pa in enumerate(parents):
  rr=R.from_quat(q[i]);gp[i]=t[i] if pa<0 else gp[pa]+gr[pa].apply(t[i]);gr.append(rr if pa<0 else gr[pa]*rr)
 return gp,gr
new=[];metrics={};bindings={}
def bake(name,d,fn,m,j=None,off=(0,0,.045),root=zero,plants=None,loop=False,yaw=None,action=None,extras=None):
 plants=plants or {'foot_L':[[0,d]],'foot_R':[[0,d]]};times=sorted(set([round(float(t),6) for t in np.arange(0,d,1/30)]+[d]+list(m.values())+[v for ss in plants.values() for ab in ss for v in ab]));fs=[];prev=None;pts=[];maxclamp=0;miny=10;maxangle=0
 for t in times:
  c=fn(t);tr,q,gp,gr,cl=pose(c);maxclamp=max(maxclamp,*cl)
  if yaw is not None:
   # Pivot around support ankle; rotate body skeleton while actor heading remains committed. Root bone stays identity.
   rot=R.from_euler('y',yaw(t),degrees=True);anchor=gp[I['foot_L']].copy();tr[1]=anchor+rot.apply(tr[1]-anchor);q[1]=(rot*R.from_quat(q[1])).as_quat();gp,gr=fk({'p':tr[1],'q':q})
  miny=min(miny,float(np.concatenate(skin(gp,gr))[:,1].min()))
  if prev is not None:
   q=np.where((np.sum(prev*q,axis=1)<0)[:,None],-q,q);maxangle=max(maxangle,float(np.degrees(2*np.arccos(np.clip(abs(np.sum(prev*q,axis=1)),0,1))).max()))
  prev=q.copy();fs.append({'t':t,'p':np.round(tr[1],6).tolist(),'q':np.round(q,7).tolist()})
  if j:
   i=I[j];pts.append([t,*np.round(gp[i],6),*np.round(gp[i]+gr[i].apply(off),6)])
 clip=dict(id=name,duration_s=d,loop=loop,markers_s=m,frames=fs,suggested_root_path={'space':'actor local metres, cumulative','columns':['time_s','x','y','z'],'samples':[[t,*np.round(root(t),6)] for t in times]},support_foot_intervals_s=plants,art_intent={'action_key':action or name,'contact_authority':'actual resolved posed sweep only; no force or damage from markers'})
 if j:clip['contact_trajectory']={'space':'rig_root','joint':j,'contact_offset_joint_local_m':list(off),'columns':['time_s','joint_x','joint_y','joint_z','tip_x','tip_y','tip_z'],'samples':pts}
 if extras:clip.update(extras)
 new.append(clip);metrics[name]={'frames':len(fs),'min_key_skin_y_m':miny,'max_ik_clamp_m':maxclamp,'max_key_rotation_step_deg':maxangle};print(name,metrics[name]);return clip
# True sprint: 28% stance, two flight intervals, larger arm drive and knee lift than ART005 run.
d=.48;speed=6.2;stance=.28
def sprint(t):
 ph=(t/d)%1;a=2*np.pi*ph; c=gait(t,d,speed,stance,True);c[1]=.67-.034*math.cos(2*a);c[3]=18;c[6]=9;c[9]=4;c[15]=-15;c[18:21]=[.115,-.23,-.24*math.cos(a)+.13];c[21:24]=[-.115,-.23,.24*math.cos(a)+.13];
 for q,ix in [(ph,30),((ph+.5)%1,33)]:
  if q>=stance:u=(q-stance)/(1-stance);c[ix+1]=.25*math.sin(math.pi*u)**2
 return c
bake('sprint',d,sprint,{'left_plant':0,'left_liftoff':d*stance,'right_plant':d/2,'right_liftoff':d*(.5+stance),'loop_end':d},root=lambda t:np.array([0,0,speed*t]),plants={'foot_L':[[0,d*stance]],'foot_R':[[d/2,d*(.5+stance)]]},loop=True,extras={'locomotion':{'reference_speed_mps':speed,'stance_fraction':stance,'stride_distance_m':speed*d,'foot_phase_offsets_cycles':{'foot_L':0,'foot_R':.5},'flight_intervals_s':[[d*stance,d/2],[d*(.5+stance),d]]}})
# Fighting bob and weaving: low silhouette and weight transfer, fixed feet. More pronounced head displacement than prior motion.
bake('fight_bob',.52,lambda t:interp([(0,ready),(.12,C((.025,.70,.015),pr=(17,-8,2),sp=(14,9,-1),ch=(8,5,0),lh=(.11,.02,.29),rh=(-.13,.00,.26))),(.25,C((.03,.625,.03),pr=(25,-8,2),sp=(18,8,-1),ch=(10,5,0),lh=(.10,.04,.29),rh=(-.12,.025,.26))),(.40,C((.025,.72,.01),pr=(13,-8,2))),(.52,ready)],t),{'anticipation_start':0,'displacement_peak':.25,'recovery_start':.32,'ready':.52},action='evade_back',extras={'evade_variant':'bob'})
bake('fight_weave_R',.55,lambda t:interp([(0,ready),(.10,C((-.05,.735,-.03),pr=(9,-14,-12),sp=(5,7,-10),ch=(3,3,-9))),(.26,C((-.125,.665,-.01),pr=(18,-20,-19),sp=(15,11,-13),ch=(7,4,-12),lh=(.10,.04,.24),rh=(-.13,.02,.27))),(.40,C((-.045,.735,0),pr=(10,-12,-7),sp=(8,10,-4))),(.55,ready)],t),{'anticipation_start':0,'displacement_peak':.26,'recovery_start':.34,'ready':.55},action='evade_R',extras={'evade_variant':'weave_R'})
# Explicit two-step lateral path, collision-resolved and zero voluntary input during the committed evasion.
def step_root(t):return np.array([-.34*smooth(t,.09,.48),0,0])
def moving_step(t):
 c=interp([(0,ready),(.13,C((-.04,.735,-.025),pr=(7,-8,-12),sp=(4,9,-5))),(.31,C((-.035,.695,-.015),pr=(13,-8,-5),sp=(8,9,-3))),(.47,C((-.015,.75,-.02),pr=(6,-8,3))),(.60,ready)],t);rr=step_root(t)
 for ix,a,b in [(33,.055,.26),(30,.29,.51)]:u=np.clip((t-a)/(b-a),0,1);c[ix:ix+3]+=np.array([-.34*smooth(t,a,b),.085*math.sin(math.pi*u)**2,0])-rr
 return c
bake('fight_step_R',.60,moving_step,{'anticipation_start':0,'lead_liftoff':.055,'lead_plant':.26,'trail_liftoff':.29,'trail_plant':.51,'recovery_start':.51,'ready':.60},root=step_root,plants={'foot_R':[[0,.055],[.26,.60]],'foot_L':[[0,.29],[.51,.60]]},action='evade_R')
# Charge hold preparation, then independent release; game owns duration while held and interruption.
loaded=C((-.065,.725,-.06),pr=(-6,-28,-7),sp=(-8,-16,-6),ch=(-3,-12,-3),lh=(.15,.045,.235),rh=(-.27,.13,-.11),rd=(-.45,.30,.84),he=(6,25,0))
bake('charge_prepare_R',.35,lambda t:interp([(0,ready),(.16,C((-.04,.75,-.05),pr=(0,-17,-5),sp=(-4,-9,-3),lh=(.13,.02,.26),rh=(-.22,.035,.06))),(.35,loaded)],t),{'charge_start':0,'charge_ready':.35,'hold_pose':.35},action='charge_R',extras={'hold_last_pose':True})
chargekey=[(0,loaded),(.14,C((-.08,.72,-.07),pr=(-8,-33,-7),sp=(-10,-18,-5),ch=(-4,-13,-4),lh=(.15,.05,.23),rh=(-.24,.18,-.15),rd=(-.5,.4,.76))),(.28,C((.02,.75,.05),pr=(13,21,4),sp=(13,10,-3),ch=(8,10,-2),lh=(.18,-.18,.19),rh=(-.08,.09,.42),rd=(0,.10,1))),(.35,C((.055,.72,.085),pr=(19,34,6),sp=(14,18,-2),ch=(8,14,-2),lh=(.20,-.27,.10),rh=(.12,-.04,.40),rd=(.45,-.1,.88))),(.42,C((.08,.72,.075),pr=(16,42,8),sp=(12,16,0),ch=(6,15,0),lh=(.22,-.28,.03),rh=(.29,-.15,.24),rd=(.9,-.1,.4))),(.61,C((.04,.75,.02),pr=(9,10,3),rh=(-.12,-.16,.27))),(.90,ready)]
bake('charge_R',.90,lambda t:interp(chargekey,t),marker(.90,.28,.35,.42,.53,.69,charge_release=0), 'hand_R',action='charge_R',extras={'requires_pose':'charge_prepare_R hold_pose'})
# Pivot spin with a stationary left support ankle and raised right foot. Body yaw via pelvis; no actor retargeting.
def spinpose(t,d=1.05,boss=False):
 u=t/d; key=[(0,ready),(.18,C((.085,.735,-.035),pr=(7,-15,6),lh=(.20,-.08,.22),rh=(-.23,.02,.08))),(.29,C((.11,.73,.01),pr=(8,0,7),lh=(.26,-.10,.16),rh=(-.36,.02,.14),rf=(-.16,.105,-.10))),(.45,C((.115,.725,.02),pr=(10,5,7),lh=(.30,-.08,.14),rh=(-.38,-.025,.10),rf=(-.16,.155,-.06))),(.61,C((.10,.72,.01),pr=(12,8,7),lh=(.28,-.14,.12),rh=(-.34,-.11,.18),rf=(-.17,.12,-.10))),(.77,C((.09,.745,-.015),pr=(8,-8,6),lh=(.20,-.09,.22),rh=(-.20,-.07,.24),rf=(-.18,0,-.17))),(1,ready)]
 c=interp(key,u)
 if boss:c[18:21]+=[.035*math.sin(np.pi*u),.035*math.sin(np.pi*u),0];c[21:24]+=[-.015*math.sin(np.pi*u),.055*math.sin(np.pi*u),0]
 return c
for name,d,a,b,c,rec,chain,boss in [('spin_R',1.05,.30,.46,.62,.74,.86,False),('rebound_spin_R',1.20,.33,.53,.74,.86,1.02,True)]:
 bake(name,d,lambda t,d=d,boss=boss:spinpose(t,d,boss),marker(d,a,b,c,rec,chain,telegraph_start=0,right_liftoff=.18*d,right_plant=.77*d),'hand_R',yaw=lambda t,d=d:360*smooth(t,.18*d,.77*d),plants={'foot_L':[[0,d]],'foot_R':[[0,.18*d],[.77*d,d]]},action=name,extras={'pivot_support':'foot_L; ankle anchored; sole yaw pivots, no full rigid-foot lock'})
# Burst uses simultaneous arm extension; actual radial contact and target eligibility handled by gameplay, not FX.
def burstkeys(d,boss):
 return [(0,ready),(.20*d,C((.0,.735,-.025),pr=(9,-5,0),sp=(7,4,0),lh=(.075,-.035,.24),rh=(-.075,-.035,.24))),(.36*d,C((0,.655,-.01),pr=(19,0,0),sp=(15,0,0),lh=(.075,.095,.25),rh=(-.075,.095,.25))),(.43*d,C((0,.755,.035),pr=(4,0,0),sp=(-8,0,0),ch=(-5,0,0),lh=(.33,.095 if boss else .0,.22),rh=(-.33,.095 if boss else .0,.22),ld=(.8,.1,.6),rd=(-.8,.1,.6))),(.58*d,C((0,.745,.015),pr=(8,0,0),lh=(.28,-.13,.20),rh=(-.28,-.13,.20))),(.8*d,C((.01,.76,-.015),lh=(.14,-.12,.25),rh=(-.15,-.13,.25))),(d,ready)]
for name,d,a,b,c,rec,chain,boss in [('burst_R',1.25,.45,.51,.54,.73,.95,False),('showboat_burst_R',1.5,.54,.645,.72,.91,1.20,True)]:
 bake(name,d,lambda t,d=d,boss=boss:interp(burstkeys(d,boss),t),marker(d,a,b,c,rec,chain,telegraph_start=0),'hand_R',action=name,extras={'additional_sweep_joints':['hand_L'],'area_contact_authority':'GP005/lead only, not hit on animation marker'})
# Paired-action reach and heave. No target animation, grip constraint or force encoded.
grab=C((.035,.71,.055),pr=(21,-3,3),sp=(12,4,-2),ch=(5,0,0),lh=(.08,-.015,.41),rh=(-.08,-.015,.41),ld=(0,.1,1),rd=(0,.1,1))
bake('grapple_R',.65,lambda t:interp([(0,ready),(.15,C((.025,.73,.005),pr=(14,-6,3),lh=(.11,.04,.26),rh=(-.12,.04,.26))),(.27,grab),(.34,grab),(.48,C((.02,.75,.01),lh=(.09,-.045,.29),rh=(-.09,-.045,.29))),(.65,ready)],t),marker(.65,.22,.27,.34,.42,.65,grip_cue=.27),'hand_R',action='grapple_R',extras={'additional_sweep_joints':['hand_L'],'on_confirmed_grip':'hold actual confirmed paired constraint pose; whiff returns guard; do not replay victim pose'})
throwstart=C((.02,.75,.01),lh=(.09,-.045,.29),rh=(-.09,-.045,.29))
bake('throw_R',.90,lambda t:interp([(0,throwstart),(.16,C((-.035,.67,-.045),pr=(16,-24,-4),sp=(9,-10,-3),lh=(.13,.015,.26),rh=(-.13,.015,.26))),(.25,C((.01,.75,.025),pr=(4,12,1),sp=(-6,14,-1),ch=(-5,9,0),lh=(.13,.20,.30),rh=(-.13,.20,.30),ld=(0,.65,.75),rd=(0,.65,.75))),(.34,C((.04,.755,.055),pr=(0,27,4),sp=(-6,19,-2),ch=(-4,12,0),lh=(.23,.15,.27),rh=(.045,.20,.38),rd=(.35,.45,.82))),(.42,C((.065,.73,.065),pr=(16,37,7),sp=(15,18,0),lh=(.23,-.17,.20),rh=(.21,-.05,.32),rd=(.75,-.1,.65))),(.60,C((.02,.75,.015),rh=(-.13,-.15,.26))),(.90,ready)],t),marker(.90,.25,.34,.42,.54,.72,throw_release=.34),'hand_R',action='throw_R',extras={'requires_confirmed_grapple':True,'additional_sweep_joints':['hand_L'],'release_cue':'actual constraint release and physical launch only if engine confirms hold; no victim displacement baked'})
# Brace distinct low shoulder charge: .18m preactive step, torso contact instead of invisible range.
def rushroot(t):return np.array([0,0,.18*smooth(t,.10,.30)])
def rush(t):
 c=interp([(0,ready),(.18,C((-.025,.67,-.04),pr=(29,-19,-5),sp=(14,-10,-4),ch=(5,-9,-2),lh=(.12,-.05,.24),rh=(-.12,-.04,.20))),(.32,C((.02,.69,.04),pr=(26,19,3),sp=(17,13,-3),ch=(8,6,0),lh=(.12,-.08,.22),rh=(-.13,-.06,.19))),(.43,C((.05,.72,.05),pr=(22,28,4),sp=(10,9,-2),ch=(6,6,0),lh=(.19,-.14,.19),rh=(-.14,-.09,.20))),(.65,C((.025,.745,.015),pr=(9,-6,3))),(.98,ready)],t);rr=rushroot(t)
 for ix,a,b in [(30,.075,.18),(33,.19,.30)]:u=np.clip((t-a)/(b-a),0,1);c[ix:ix+3]+=np.array([0,.055*math.sin(np.pi*u)**2,.18*smooth(t,a,b)])-rr
 return c
bake('shoulder_rush_R',.98,rush,marker(.98,.32,.38,.46,.56,.76,telegraph_start=0,lead_liftoff=.075,lead_plant=.18,trail_liftoff=.19,trail_plant=.30),'chest',off=(-.14,0,.13),root=rushroot,plants={'foot_L':[[0,.075],[.18,.98]],'foot_R':[[0,.19],[.30,.98]]},action='shoulder_rush_R')
# Staged fictional tool actions: actual hand trajectory with distinct visual arc/cast. No ranged simulation.
bake('blade_arc_R',.84,lambda t:interp([(0,ready),(.19,C((-.05,.745,-.04),pr=(-4,-26,-4),sp=(-8,-18,-5),ch=(-4,-10,-3),rh=(-.27,.18,-.14),rd=(-.6,.55,-.55))),(.31,C((.02,.755,.04),pr=(12,14,3),sp=(12,9,-2),ch=(8,7,0),rh=(-.12,.11,.41),rd=(0,.25,1))),(.41,C((.07,.72,.08),pr=(16,36,7),sp=(14,19,0),ch=(6,12,0),rh=(.24,-.13,.29),rd=(.82,-.3,.5))),(.56,C((.04,.74,.03),rh=(.06,-.20,.25),rd=(.45,-.15,.85))),(.84,ready)],t),marker(.84,.30,.35,.43,.54,.65),'hand_R',off=(0,0,.66),action='blade_arc_R')
bake('pulse_cast_R',.83,lambda t:interp([(0,ready),(.20,C((-.04,.73,-.04),pr=(2,-17,-4),lh=(.09,.05,.25),rh=(-.11,.05,.23))),(.37,C((.02,.76,.04),pr=(13,12,2),sp=(9,8,-2),lh=(.11,-.04,.30),rh=(-.10,.07,.42),rd=(0,.1,1))),(.45,C((.0,.75,-.03),pr=(-4,-6,0),rh=(-.14,.04,.26))),(.63,C((.02,.77,-.02))),(.83,ready)],t),marker(.83,.36,.38,.40,.49,.67,cast_release=.38),'hand_R',off=(0,0,.43),action='pulse_cast_R',extras={'cast_cue':'abstract prototype, no projectile or hit authority'})
# Mirror exact transforms & roots; left actions require mirrored guard stance/blend. Actual contact joint changes.
swap=[I[n[:-1]+('R' if n.endswith('_L') else 'L')] if n.endswith(('_L','_R')) else i for i,n in enumerate(names)]
for c in copy.deepcopy(new):
 if not c['id'].endswith('_R') or c['id'] in ['blade_arc_R','pulse_cast_R']:continue
 n=c['id'].replace('_R','_L');c['id']=n;c['art_intent']['action_key']=c['art_intent']['action_key'].replace('_R','_L');c['art_intent']['requires_mirrored_guard']=True;c['support_foot_intervals_s']={'foot_L':c['support_foot_intervals_s']['foot_R'],'foot_R':c['support_foot_intervals_s']['foot_L']};c['markers_s']={k.replace('right_','left_'):v for k,v in c['markers_s'].items()}
 if 'evade_variant' in c:c['evade_variant']=c['evade_variant'].replace('_R','_L')
 if 'requires_pose' in c:c['requires_pose']=c['requires_pose'].replace('_R','_L')
 if 'additional_sweep_joints' in c:c['additional_sweep_joints']=['hand_R']
 if 'pivot_support' in c:c['pivot_support']=c['pivot_support'].replace('foot_L','foot_R')
 for a in c['suggested_root_path']['samples']:a[1]*=-1
 tr=c.get('contact_trajectory');
 if tr:
  tr['joint']=tr['joint'].replace('_R','_L');tr['contact_offset_joint_local_m'][0]*=-1;tr['samples']=[];i=I[tr['joint']];off=tr['contact_offset_joint_local_m']
 for f in c['frames']:
  f['p']=(np.array(f['p'])*[-1,1,1]).tolist();f['q']=(np.array(f['q'])[swap]*[1,-1,-1,1]).tolist()
  if tr:gp,gr=fk(f);tr['samples'].append([f['t'],*np.round(gp[i],6),*np.round(gp[i]+gr[i].apply(off),6)])
 new.append(c);metrics[n]={'frames':len(c['frames']),'derived_mirror_of':n.replace('_L','_R')}
pack={k:copy.deepcopy(old[k]) for k in ['source_rig','sample_rate_nominal_hz','encoding']};pack.update(request_id='ART-010B',version='0.3',status='delivered_offline_pending_runtime',clips=new,provenance='Original ART010 authored pose targets and deterministic ART005 IK bake; mirrored side derivatives. No external motion.');(A/'ART-010_motion.json').write_text(json.dumps(pack,separators=(',',':'),allow_nan=False)+'\n')
records={}
for c in new:
 k=c['art_intent']['action_key'];records.setdefault(k,[]).append({'clip':c['id'],'duration_s':c['duration_s'],'markers_s':c['markers_s'],'support_foot_intervals_s':c['support_foot_intervals_s'],'cumulative_root_samples_s_m':c['suggested_root_path']['samples'],'contact_joint':c.get('contact_trajectory',{}).get('joint'),'nominal_contact_offset_m':c.get('contact_trajectory',{}).get('contact_offset_joint_local_m'),'requires_mirrored_guard':c['art_intent'].get('requires_mirrored_guard',False),'variant':'charge_prepare' if c['id'].startswith('charge_prepare') else c.get('evade_variant','moving' if 'fight_step' in c['id'] else 'committed') })
(A/'ART-010_action_map.json').write_text(json.dumps({'request_id':'ART-010D','version':'0.3','source_motion_files':[{'path':str(p.relative_to(D)),'sha256':sha(p)} for p in paths],'action_bindings':records,'preserve_ART009_bindings':True,'units':'seconds, actor-local cumulative metres +Z/+X; GP ms/mm','semantics':['Root bone stays identity. Collision-resolve deltas at fixed commit heading. Sprint is reference-speed gait, not input during commitment. Spins pivot supporting ankle and rotate visual body only.','Charge prepare .35s then hold last pose until legal release; charge_R/L release clip starts loaded. Cancel blends to guard. Grapple actual paired confirmation/hold required; throw cue not force.','Actual contact/launch/land/finisher/parry/critical confirmed by resolver, not animation. Bob/weave do not grant immunity. Boss actions use same commitment/eligibility; actual timings supersede fixture timings only after lead approval.','GP005 aliases launch_R -> prior high_kick_R, boss_slam -> showboat_burst_R, boss_sweep -> rebound_spin_R; bob -> evade_back. New tool meshes are staged prototypes; existing gp.tool.puff remains compatible and no catalogue mutation.']},separators=(',',':'))+'\n');(E/'authoring_metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
