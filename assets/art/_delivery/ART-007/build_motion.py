"""ART-007 original local animation data. python build_motion.py ART001_005_REPO ART006_REPO OUTPUT_REPO."""
import sys,json,hashlib,copy,math
from pathlib import Path
D=Path(sys.argv[1]); D6=Path(sys.argv[2]); O=Path(sys.argv[3]); A=O/'assets/art'; M=A/'characters/motion'; E=A/'_delivery/ART-007'; M.mkdir(parents=True,exist_ok=True); E.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
oldpath=D/'assets/art/characters/motion/ART-005_motion.json'; p6=D6/'assets/art/characters/motion/ART-006_motion.json'; old=json.loads(oldpath.read_text()); old6=json.loads(p6.read_text());source=D/'assets/art/_delivery/ART-005/build.py'
assert sha(oldpath)=='ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a'; assert sha(p6)=='407a6ea32b54e02e55fbb8d9af766d0115169de255f6901ffe13af7ec5470587'; assert hashlib.sha1(b'blob '+str(len(source.read_bytes())).encode()+b'\0'+source.read_bytes()).hexdigest()=='d23bbe292c04671ee699163e83a1f53ad4d3bd25'
argv=sys.argv;sys.argv=['build.py',str(D/'assets/art/characters/stickman_base.glb'),str(O)];exec(compile(source.read_text().split('ready_a=ready.copy()')[0].replace("'assets/art/_delivery/ART-005'","'assets/art/_delivery/ART-007'"),str(source),'exec'));sys.argv=argv
# Art controls target animation-space hands, feet and torso; no real-world combat advice.
def C(p=(.025,.785,-.025),pr=(5,-8,3),sp=(4,9,-2),ch=(2,6,-1),lh=(.13,-.09,.29),rh=(-.17,-.15,.25),ld=(0,0,1),rd=(0,0,1),lf=(.18,0,.15),rf=(-.18,0,-.17),he=(-4,-2,0),ne=(-4,-6,0)):
 return control(p,pr,sp,ch,ne,he,lh,rh,ld,rd,lf,rf)
def atk(side,body=False):
 s=1 if side=='L' else -1; dur=.44 if body else .405; wind=.105 if body else .085; peak=.18 if body else .15; end=.245 if body else .205; rec=.285 if body else .25
 def c(p,pr,sp,ch,hit,other,dir,he):
  lh,rh=(hit,other) if s==1 else (other,hit);ld,rd=(dir,(0,0,1)) if s==1 else ((0,0,1),dir)
  return C(p,pr,sp,ch,lh,rh,ld,rd,he=he)
 # Slightly deeper hip/torso compression for the body variation, higher hand arc for head-level intent.
 windup=c((.025-s*.035,.755 if body else .775,-.065),(9 if body else 4,s*18,-s*5),(9 if body else 0,s*12,s*3),(4,s*8,s*1),(s*.21,-.15 if body else -.035,.045),(-s*.13,-.12,.285),(s*.12,0,1),(-4,-s*25,0))
 contact=c((.025+s*.035,.69 if body else .79,.055),(19 if body else 4,-s*17,s*4),(16 if body else 1,-s*14,-s*2),(6 if body else 2,-s*7,0),(s*.015,-.22 if body else .245,.405),(-s*.17,-.10,.26),(0,-.12 if body else .10,1),(-12 if body else -3,s*21,0))
 through=c((.025+s*.045,.71 if body else .78,.065),(13 if body else 6,-s*26,s*5),(9 if body else 3,-s*15,-s*3),(5,-s*9,0),(-s*.08,-.23 if body else .105,.38),(-s*.18,-.11,.24),(-s*.35,-.05,1),(-8,s*29,0))
 recover=c((.025+s*.02,.765,.015),(7,-s*8,s*3),(5,-s*4,-s*2),(2,-s*3,0),(s*.14,-.16,.25),(-s*.14,-.13,.27),(0,0,1),(-4,s*9,0))
 m={'anticipation_start':0,'windup_end':wind,'forward_stroke_start':wind,'contact_start':peak-.026,'contact_peak':peak,'contact_end':end,'follow_through':end,'recovery_start':rec,'ready':dur}
 return dur,[(0,ready),(wind,windup),(peak,contact),(end,through),(rec,recover),(dur,ready)],m,'hand_'+side,{'aim_intent':'torso' if body else 'head','limb':'arm_'+side,'action_key':'light_'+side}
spec=[]
for side in ['L','R']:
 for body in [False,True]:
  d,rows,m,j,meta=atk(side,body);spec.append(('punch_'+side+('_body' if body else '_head'),d,rows,m,j,meta,None))
# Guard recoil does not grant immunity: both elbows remain raised; hit side folds briefly.
for side in ['L','R']:
 s=1 if side=='L' else -1;d=.37
 lh=(.09,.01,.22) if s==1 else (.17,-.075,.28);rh=(-.09,.01,.22) if s==-1 else (-.17,-.075,.28)
 rows=[(0,ready),(.065,C((.025-s*.07,.755,-.085),(-8,s*10,-s*9),(-9,s*12,-s*7),(-4,s*6,-s*2),lh,rh,he=(5,-s*14,s*5))),(.15,C((.025-s*.045,.755,-.05),(1,s*6,-s*5),(0,s*7,-s*4),(0,s*5,-s*2),lh,rh,he=(0,-s*9,0))),(.25,C()),(d,ready)]
 spec.append(('guard_recoil_'+side,d,rows,{'reaction_start':0,'recoil_peak':.065,'recovery_start':.15,'ready':d},None,{'action_key':'guard_'+side,'reaction_limb':'arm_'+side},None))
# Bob/weave: planted feet, lateral and vertical head movement, no implied dodge invulnerability.
for side in ['center','L','R']:
 s={'center':0,'L':1,'R':-1}[side];d=.42 if not s else .48;peak=.19 if not s else .23
 rows=[(0,ready),(.09,C((.025+s*.04,.735,-.025),(12,-s*4,-s*5),(12,s*4,-s*6),(4,s*3,-s*4),he=(-10,-s*5,0))), (peak,C((.025+s*.11,.60 if not s else .64,-.005),(17,-s*9,-s*9),(18,s*5,-s*12),(6,s*4,-s*9),(.13,-.07,.29),(-.14,-.09,.28),he=(-16,0,s*10))),(.34,C((.025+s*.035,.745,-.02),(8,-s*4,-s*3),(6,s*4,-s*3),(3,s*3,-s*2))), (d,ready)]
 spec.append(('bob' if s==0 else 'weave_'+side,d,rows,{'anticipation_start':0,'displacement_peak':peak,'recovery_start':.30,'ready':d},None,{'action_key':None if not s else 'evade_'+side,'visual_only_no_invulnerability':True},None))
# Sidesteps use explicit suggested root path, fixed rig root and foot positions relative to it.
# World step sequence: lead foot moves then trail foot; relative stance ends exactly at guard.
for side in ['L','R','back']:
 s={'L':1,'R':-1,'back':0}[side];d=.66;delta=np.array([s*.48,0,-.42 if side=='back' else 0]); leadL=side=='L'; lf0=np.array([.18,0,.15]);rf0=np.array([-.18,0,-.17]);
 def foot(t,first,delta=delta):
  a,b=(.07,.29) if first else (.32,.56);u=np.clip((t-a)/(b-a),0,1);q=u*u*(3-2*u);return delta*q+np.array([0,.10*math.sin(math.pi*u)**2,0])
 def root(t,delta=delta):
  u=np.clip((t-.08)/.49,0,1);return delta*(u*u*(3-2*u))
 def dodge(t,root=root,foot=foot,lf0=lf0,rf0=rf0,leadL=leadL,s=s,d=d):
  rr=root(t);lf=lf0+foot(t,leadL)-rr;rf=rf0+foot(t,not leadL)-rr;h=math.sin(math.pi*t/d)**2
  return C((.025+s*.04*h,.785-.075*h,-.025),(5+6*h,-8+s*6*h,3-s*6*h),(4+5*h,9-s*5*h,-2-s*6*h),(2,6,-1-s*2*h),lf=lf,rf=rf)
 spec.append(('sidestep_'+side if side!='back' else 'evade_back',d,dodge,{'anticipation_start':0,'lead_liftoff':.07,'lead_plant':.29,'trail_liftoff':.32,'trail_plant':.56,'recovery_start':.56,'ready':d},None,{'action_key':'evade_'+side,'visual_only_no_invulnerability':True},root))
clips=[];metrics={}
for name,d,rows,m,j,meta,root in spec:
 fn=rows if callable(rows) else lambda t:interp(rows,t)
 times=sorted(set([round(t,6) for t in np.arange(0,d,1/30)]+[d]+list(m.values())));frames=[]; points=[]; previous=None;low=10;high=-10;maxclamp=0;maxstep=0
 for t in times:
  c=fn(t);tr,q,gp,gr,clamp=pose(c);maxclamp=max(maxclamp,*clamp)
  if previous is not None:q=np.where((np.sum(previous*q,axis=1)<0)[:,None],-q,q);maxstep=max(maxstep,float(np.max(np.degrees(2*np.arccos(np.clip(abs(np.sum(q*previous,axis=1)),0,1))))))
  previous=q.copy();vv=np.concatenate(skin(gp,gr));low=min(low,float(vv[:,1].min()));high=max(high,float(vv[:,1].max()));frames.append({'t':t,'p':np.round(tr[1],6).tolist(),'q':np.round(q,7).tolist()})
  if j:
   idx=I[j];offset=[0,0,.045];points.append([t,*np.round(gp[idx],6),*np.round(gp[idx]+gr[idx].apply(offset),6)])
 clip={'id':name,'duration_s':d,'loop':False,'markers_s':m,'frames':frames,'art_intent':meta}
 if j:clip['contact_trajectory']={'space':'rig_root','joint':j,'contact_offset_joint_local_m':offset,'columns':['time_s','joint_x','joint_y','joint_z','tip_x','tip_y','tip_z'],'samples':points,'intent':'nominal fist center only; actual posed shape cast and region/eligibility engine-owned'}
 if root:clip['suggested_root_path']={'space':'actor local metres','columns':['time_s','x','y','z'],'samples':[[t,*np.round(root(t),6)] for t in times],'intent':'lead collision-resolves actual displacement; no teleport, no root transform or immunity in animation; adapt feet if blocked'}
 clips.append(clip);metrics[name]={'frames':len(frames),'min_key_skin_y_m':low,'max_key_skin_y_m':high,'max_ik_clamp_m':maxclamp,'max_local_key_step_deg':maxstep};print(name,metrics[name])
# Derived exact lateral mirrors preserve timings and lengths; mirrored guard is an explicit separate
# stance, not the ordinary ART005 guard. Lead blends/steps to mirrored stance before selecting these.
# Absolute local quaternions mirror under reflection F=diag(-1,1,1): q'=(qx,-qy,-qz,qw).
swap=[I[n[:-1]+('R' if n.endswith('_L') else 'L')] if n.endswith(('_L','_R')) else i for i,n in enumerate(names)]
for orig,new,action,joint,offset in [('ready_guard','ready_guard_mirrored',None,None,None),('heavy_swing','heavy_swing_L','heavy_L','hand_L',[0,0,.045]),('standing_kick','standing_kick_L','kick_L','foot_L',[0,-.047,.17]),('grounded_kick','grounded_kick_L','grounded_L','foot_L',[0,-.09,.065]),('grounded_strike','grounded_strike_L','grounded_L','hand_L',[0,0,.045])]:
 src=next(c for c in old['clips']+old6['clips'] if c['id']==orig); frames=[]; points=[]
 for f in src['frames']:
  q=np.array(f['q'])[swap]*np.array([1,-1,-1,1]);p=np.array(f['p'])*np.array([-1,1,1]);frames.append({'t':f['t'],'p':p.tolist(),'q':q.tolist()})
  if joint:
   tr=rest.copy();tr[1]=p;gp=np.zeros((18,3));rot=[R.identity() for _ in names];
   for i,pa in enumerate(parents):
    gp[i]=tr[i] if pa<0 else gp[pa]+rot[pa].apply(tr[i]);rot[i]=R.from_quat(q[i]) if pa<0 else rot[pa]*R.from_quat(q[i])
   i=I[joint];points.append([f['t'],*np.round(gp[i],6),*np.round(gp[i]+rot[i].apply(offset),6)])
 clip={'id':new,'duration_s':src['duration_s'],'loop':src['loop'],'markers_s':copy.deepcopy(src['markers_s']),'frames':frames,'art_intent':{'action_key':action,'derived_mirror_of':orig,'requires_mirrored_guard':True,'limb':('arm_L' if joint=='hand_L' else 'leg_L') if joint else None}}
 if joint:clip['contact_trajectory']={'space':'rig_root','joint':joint,'contact_offset_joint_local_m':offset,'columns':['time_s','joint_x','joint_y','joint_z','tip_x','tip_y','tip_z'],'samples':points,'intent':'nominal visual point only; lead owns actual swept shape'}
 clips.append(clip);metrics[new]={'frames':len(frames),'derived_mirror_of':orig,'mirrored_guard_required':True}
pack={k:copy.deepcopy(old[k]) for k in ['source_rig','sample_rate_nominal_hz','encoding']};pack.update(request_id='ART-007B',version='0.3',id_status='proposed art adapter',status='delivered_offline_tested_pending_integration',source_motion_sha256=sha(oldpath),source_art006_sha256=sha(p6),provenance='Original key poses and deterministic bake, exact ART-005 solver, STICKMAN: VANCOUVER commercial project use; no external animation.',clips=clips)
(M/'ART-007_motion.json').write_text(json.dumps(pack,separators=(',',':'),allow_nan=False)+'\n');(E/'motion_authoring_metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
