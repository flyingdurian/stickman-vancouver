import sys,json,hashlib,copy,math
from pathlib import Path
import numpy as np
D=Path(sys.argv[1]);O=Path(sys.argv[2]);E=O/'assets/art/_delivery/ART-009';A=O/'assets/art/characters/motion/ART-009';A.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();source=D/'assets/art/_delivery/ART-005/build.py';base=D/'assets/art/characters/stickman_base.glb';paths=[D/f'assets/art/characters/motion/ART-00{i}_motion.json' for i in [5,6,7]]; packs=[json.loads(p.read_text()) for p in paths];old=packs[0];clips0={c['id']:c for p in packs for c in p['clips']}
assert sha(paths[2])=='5d948f8e66018ae8bd769abd905533b150b46dd9ef2c5a482a028cc56d69361f';assert sha(base)==old['source_rig']['sha256'];assert sha(paths[0])=='ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a';assert sha(paths[1])=='407a6ea32b54e02e55fbb8d9af766d0115169de255f6901ffe13af7ec5470587'
argv=sys.argv;sys.argv=['build.py',str(base),str(O)];exec(compile(source.read_text().split('ready_a=ready.copy()')[0].replace("'assets/art/_delivery/ART-005'","'assets/art/_delivery/ART-009'"),str(source),'exec'));sys.argv=argv
# Deliberately stylized animation targets, not gameplay damage/force policy.
def K(p,rf,*,pitch=0,pr=(5,-8,3),sp=(4,9,-2),ch=(2,6,-1),lh=(.13,-.09,.29),rh=(-.17,-.15,.25),rd=(0,0,1)):
 return control(p=p,pr=pr,sp=sp,ch=ch,ne=(-4,-6,0),he=(-4,-2,0),lh=lh,rh=rh,rd=rd,lf=(.18,0,.15),rf=rf,rp=pitch)
# Large readable anticipation, high extended foot, recoil and reset on same planted leg.
key=[(0,ready),(.13,K((.105,.755,-.055),(-.18,0,-.17),pr=(2,-16,8),sp=(-5,12,-6))),(.25,K((.145,.74,.02),(-.19,.57,.10),pitch=-28,pr=(-12,-22,8),sp=(-8,12,-6),lh=(.20,-.06,.23),rh=(-.26,-.08,.08))),(.30,K((.15,.735,.04),(-.15,.93,.31),pitch=-37,pr=(-17,-12,9),sp=(-10,8,-7),lh=(.24,-.14,.18),rh=(-.25,-.18,.08))),(.38,K((.155,.73,.045),(-.10,1.17,.35),pitch=-44,pr=(-23,3,9),sp=(-12,4,-7),lh=(.24,-.20,.10),rh=(-.26,-.21,.04))),(.46,K((.15,.73,.04),(-.12,.90,.39),pitch=-24,pr=(-16,9,8),sp=(-8,0,-6))),(.55,K((.13,.74,.02),(-.16,.52,.22),pitch=-12,pr=(-7,4,7),sp=(-4,4,-6))),(.69,K((.105,.75,-.015),(-.18,.09,-.06),pitch=8,pr=(3,-8,6))),(.79,K((.065,.77,-.02),(-.18,0,-.17))),(.98,ready)]
# Heavy step-in: both feet advance .14m before active contact, foot targets compensated against explicit cumulative root curve.
def smooth(t,a,b):u=np.clip((t-a)/(b-a),0,1);return float(u*u*(3-2*u))
def rootstep(t):return np.array([0.,0.,.14*smooth(t,.025,.205)])
def stepfoot(t,a,b):u=np.clip((t-a)/(b-a),0,1);return np.array([0,.045*math.sin(math.pi*u)**2,.14*smooth(t,a,b)])
def stepheavy(t):
 c=interp(heavy,t).copy();rr=rootstep(t);c[30:33]+=stepfoot(t,.015,.095)-rr;c[33:36]+=stepfoot(t,.105,.205)-rr;return c
mk={'anticipation_start':0,'windup_end':.25,'forward_stroke_start':.25,'contact_start':.30,'contact_peak':.38,'launch_cue':.38,'contact_end':.46,'follow_through':.46,'recovery_start':.55,'chain_open':.79,'ready':.98,'support_L_plant':0,'right_liftoff':.13,'right_plant':.79}
ms=copy.deepcopy(clips0['heavy_swing']['markers_s']);ms.update(chain_open=.43,lead_liftoff=.015,lead_plant=.095,trail_liftoff=.105,trail_plant=.205)
new=[]; metrics={};
def bake(name,d,fn,m,j,offset,root,plants,action):
 times=sorted(set([round(t,6) for t in np.arange(0,d,1/30)]+[d]+list(m.values())+[a for a in sum([list(x) for x in plants.values()],[]) for a in a]));frames=[];pts=[];prev=None;maxclamp=0;miny=9;maxangle=0
 for t in times:
  c=fn(t);tr,q,gp,gr,cl=pose(c);maxclamp=max(maxclamp,*cl);v=np.concatenate(skin(gp,gr));miny=min(miny,float(v[:,1].min()));
  if prev is not None:q=np.where((np.sum(prev*q,axis=1)<0)[:,None],-q,q);maxangle=max(maxangle,float(np.degrees(2*np.arccos(np.clip(abs(np.sum(q*prev,axis=1)),0,1))).max()))
  prev=q.copy();frames.append({'t':t,'p':np.round(tr[1],6).tolist(),'q':np.round(q,7).tolist()});i=I[j];pts.append([t,*np.round(gp[i],6),*np.round(gp[i]+gr[i].apply(offset),6)])
 clip={'id':name,'duration_s':d,'loop':False,'markers_s':m,'frames':frames,'contact_trajectory':{'space':'rig_root','joint':j,'contact_offset_joint_local_m':offset,'columns':['time_s','joint_x','joint_y','joint_z','tip_x','tip_y','tip_z'],'samples':pts},'suggested_root_path':{'space':'actor local metres, cumulative','columns':['time_s','x','y','z'],'samples':[[t,*np.round(root(t),6)] for t in times]},'support_foot_intervals_s':plants,'art_intent':{'action_key':action,'contact_authority':'actual posed sweep only, no launch/damage authority'}};new.append(clip);metrics[name]={'frames':len(frames),'min_key_skin_y_m':miny,'max_ik_clamp_m':maxclamp,'max_key_rotation_step_deg':maxangle};print(name,metrics[name])
bake('high_kick_R',.98,lambda t:interp(key,t),mk,'foot_R',[0,-.025,.16],lambda t:np.zeros(3),{'foot_L':[[0,.98]],'foot_R':[[0,.13],[.79,.98]]},'high_kick_R')
bake('step_heavy_R',.62,stepheavy,ms,'hand_R',[0,0,.045],rootstep,{'foot_L':[[0,.015],[.095,.62]],'foot_R':[[0,.105],[.205,.62]]},'heavy_R')
# exact mirrored derivatives; use mirrored guard stance at endpoints.
swap=[I[n[:-1]+('R' if n.endswith('_L') else 'L')] if n.endswith(('_L','_R')) else i for i,n in enumerate(names)]
def fk(f):
 q=np.array(f['q']);t=rest.copy();t[1]=f['p'];gp=np.zeros((18,3));gr=[]
 for i,pa in enumerate(parents):
  rr=R.from_quat(q[i]);gp[i]=t[i] if pa<0 else gp[pa]+gr[pa].apply(t[i]);gr.append(rr if pa<0 else gr[pa]*rr)
 return gp,gr
for c in copy.deepcopy(new):
 n=c['id'].replace('_R','_L');c['id']=n;c['art_intent']['action_key']=c['art_intent']['action_key'].replace('_R','_L');c['art_intent']['requires_mirrored_guard']=True;c['support_foot_intervals_s']={'foot_L':c['support_foot_intervals_s']['foot_R'],'foot_R':c['support_foot_intervals_s']['foot_L']};c['markers_s']={k.replace('support_L','support_R').replace('right_','left_'):v for k,v in c['markers_s'].items()};tr=c['contact_trajectory'];tr['joint']=tr['joint'].replace('_R','_L');tr['samples']=[];i=I[tr['joint']];off=np.array(tr['contact_offset_joint_local_m']);
 for f in c['frames']:
  f['p']=(np.array(f['p'])*[-1,1,1]).tolist();f['q']=(np.array(f['q'])[swap]*[1,-1,-1,1]).tolist();gp,gr=fk(f);tr['samples'].append([f['t'],*np.round(gp[i],6),*np.round(gp[i]+gr[i].apply(off),6)])
 new.append(c);metrics[n]={'derived_mirror_of':n.replace('_L','_R'),'frames':len(c['frames'])}
# Binding and support metadata for existing exact clips. This is not a new clip copy nor a new rule resolver.
# Measure support windows from actual sampled original foot sole/ankle geometry. Identify contiguous low/low-motion intervals;
# active planted intervals below are independently checked at 120Hz before delivery.
def sample(c,t):
 ts=np.array([f['t'] for f in c['frames']]);fs=c['frames'];i=max(0,min(len(ts)-2,int(np.searchsorted(ts,t,side='right')-1)));a,b=fs[i],fs[i+1];u=np.clip((t-ts[i])/(ts[i+1]-ts[i]),0,1);q0=np.array(a['q']);q1=np.array(b['q']);q=np.stack([Slerp([0,1],R.from_quat([q0[j],q1[j]]))([u]).as_quat()[0] for j in range(18)]);return {'t':t,'p':(np.array(a['p'])*(1-u)+np.array(b['p'])*u).tolist(),'q':q.tolist()}
def derive_plants(c,root_samples=None):
 d=c['duration_s'];tt=np.array(sorted(set([round(t,6) for t in np.arange(0,d,1/120)]+[d]+list(c['markers_s'].values()))));result={};coords={};
 for t in tt:
  gp,gr=fk(sample(c,t));rr=np.zeros(3) if root_samples is None else np.array([np.interp(t,np.array(root_samples)[:,0],np.array(root_samples)[:,j]) for j in (1,2,3)]);
  for side in ('L','R'):
   i=I['foot_'+side];sole=float((gp[i]+gr[i].apply(shoe[i]))[:,1].min());coords.setdefault(side,[]).append([*gp[i]+rr,sole])
 for side,arr in coords.items():
  a=np.array(arr);valid=(a[:,3]<=.012);windows=[];start=None;anchor=None
  for k,t in enumerate(tt):
   if valid[k] and (start is None or np.linalg.norm(a[k,:3]-anchor)<=.035):
    if start is None:start=k;anchor=a[k,:3]
   else:
    if start is not None and tt[k-1]-tt[start]>=.05:windows.append([float(tt[start]),float(tt[k-1])])
    start=None;anchor=None
    if valid[k]:start=k;anchor=a[k,:3]
  if start is not None and tt[-1]-tt[start]>=.05:windows.append([float(tt[start]),float(tt[-1])]);result['foot_'+side]=windows
  else:result['foot_'+side]=windows
 return result
bindings={}
for s in ['L','R']:
 for aim in ['head','body']:
  bindings.setdefault('light_'+s,[]).append(('punch_'+s+'_'+aim,aim))
 bindings['heavy_'+s]=[('heavy_swing' if s=='R' else 'heavy_swing_L','default'),('step_heavy_'+s,'optional_step_in')];bindings['kick_'+s]=[('standing_kick' if s=='R' else 'standing_kick_L','low')];bindings['high_kick_'+s]=[('high_kick_'+s,'high')];bindings['grounded_hand_'+s]=[('grounded_strike' if s=='R' else 'grounded_strike_L','grounded_hand')];bindings['grounded_foot_'+s]=[('grounded_kick' if s=='R' else 'grounded_kick_L','grounded_foot')];bindings['grounded_'+s]=bindings['grounded_foot_'+s];bindings['guard_'+s]=[('guard_recoil_'+s,'confirmed_reaction')];bindings['evade_'+s]=[('sidestep_'+s,'moving'),('weave_'+s,'planted')]
bindings['evade_back']=[('evade_back','moving')]
allc=clips0|{c['id']:c for c in new};records={}
for action,opts in bindings.items():
 for name,variant in opts:
  if name in records:continue
  c=allc[name];d=c['duration_s'];m=copy.deepcopy(c['markers_s']);root=c.get('suggested_root_path',{}).get('samples',[[0,0,0,0],[d,0,0,0]]);plant=c.get('support_foot_intervals_s') or derive_plants(c,root);j=c.get('contact_trajectory',{}).get('joint') or ('hand_R' if 'swing' in name else None);off=c.get('contact_trajectory',{}).get('contact_offset_joint_local_m',c.get('contact_trajectory',{}).get('tool_tip_offset_hand_local_m'))
  if 'contact_start' in m:m['chain_open']=m.get('chain_open',m.get('recovery_start',d)) # visual proposal; GP controls legal cut/expiry
  records[name]={'source':'ART-009' if name in {x['id'] for x in new} else next(f'ART-00{i}' for i,p in zip([5,6,7],packs) if name in {x['id'] for x in p['clips']}),'duration_s':d,'markers_s':m,'support_foot_intervals_s':plant,'cumulative_root_samples_s_m':root,'contact_joint':j,'nominal_contact_offset_m':off,'requires_mirrored_guard':c.get('art_intent',{}).get('requires_mirrored_guard',False)}
# Reference-speed movement curve adapters for locomotion, not attack translation.
for name in ['walk','run','limp_L','limp_R']:
 c=clips0[name];d=c['duration_s'];speed=c['locomotion']['reference_speed_mps'];rr=[[0,0,0,0],[d,0,0,d*speed]];records[name]={'source':'ART-006' if name.startswith('limp') else 'ART-005','duration_s':d,'markers_s':c['markers_s'],'support_foot_intervals_s':({'foot_L':[[0,.504]],'foot_R':[[0,.054],[.45,.9]]} if name=='walk' else {'foot_L':[[0,.256]],'foot_R':[[.32,.576]]} if name=='run' else {'foot_'+name[-1]:[[0,.516]],'foot_'+('R' if name[-1]=='L' else 'L'):[[0,.072],[.432,1.2]]}),'cumulative_root_samples_s_m':rr,'reference_speed_mps':speed,'loop':True,'contact_joint':None,'intent':'reference-speed gait only; adapt playback and stride to confirmed movement, not attack commitment'}
pack={k:copy.deepcopy(old[k]) for k in ['source_rig','sample_rate_nominal_hz','encoding']};pack.update(request_id='ART-009B',version='0.3',status='delivered_offline_tested_pending_integration',clips=new,provenance='Original authored high kick and planted step-in heavy, mirrored derivatives, original ART005 IK bake. No external motion.');(A/'ART-009_motion.json').write_text(json.dumps(pack,separators=(',',':'))+'\n')
map={'request_id':'ART-009C','version':'0.3','status':'local adapter agreed on #75, lead integration pending','source_motion_files':[{'path':str(p.relative_to(D)),'sha256':sha(p)} for p in paths],'action_bindings':{k:[{'clip':n,'variant':v} for n,v in opts] for k,opts in bindings.items()},'clip_adapters':records,'rule_units':'samples seconds/metres; GP004 integer ms/mm. +X left, +Z forward, fixed commit heading.','semantics':['Cumulative root displacement applied as difference between successive samples, collision resolved by lead; never additionally move from player input during commitment. Root remains identity in rig. If blocked, adapt/abort movement without teleport or homing; foot IK adaptation lead-owned.','Attack active phase has zero voluntary displacement; standard source clips have zero root motion, optional step-heavy advances 0.14m before contact. Evades use original ART007 paths; those are not attack-step caps.','Support intervals mark visual foot plant; trigger audio only on actual new plant edge; high kick launch cue is a timing hint only, resolved eligible launch triggers sound; no force/damage/effect from marker.','Chain-open marker is proposed earliest visual recovery window, not automatic cancel/hit; GP004 stamina/buffer/whiff/guard/interrupt rules apply. Grounded priority over standing high, legacy grounded maps foot. Puff Paddle stays heavy_R, actual tool sweep and gameplay recovery extension.']};(A/'ART-009_action_map.json').write_text(json.dumps(map,separators=(',',':'))+'\n');(E/'authoring_metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
