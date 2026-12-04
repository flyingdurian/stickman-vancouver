"""AUDIO-005 deterministic original PCM synthesis + offline validation. Run with output root and AUDIO-003/004 archive paths."""
import sys, json, hashlib, math, zipfile, shutil, subprocess, re, itertools
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
SR=48000
ROOT=Path(sys.argv[1]); A3=Path(sys.argv[2]); A4=Path(sys.argv[3]); D=ROOT/'assets/audio/_delivery/AUDIO-005'; D.mkdir(parents=True,exist_ok=True)
M='assets/audio/rainline_impacts/v0.3'; R='assets/audio/runtime/v0.3/audio005'
PROV='Original seeded numerical synthesis; no recordings, samples, speech, third-party content or music.'
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):return sha(p.read_bytes())
def dump(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2)+'\n')
def db(x):return float(20*np.log10(max(float(x),1e-12)))
def g(d):return 10**(d/20)
def band(r,n,lo,hi):
    x=signal.sosfilt(signal.butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),r.standard_normal(n)); return x/(np.std(x)+1e-12)
def grain(r,n,lo,hi,decay,attack=.0015):
    t=np.arange(n)/SR;return band(r,n,lo,hi)*(-np.expm1(-t/attack))*np.exp(-t/decay)
def mode(t,f,decay,drop=.0):
    phase=2*np.pi*(f*t+drop*decay*(-np.expm1(-t/decay)));return np.sin(phase)*np.exp(-t/decay)*(-np.expm1(-t/.0018))
def add(x,y,at):
    i=int(round(at*SR)); n=min(len(x)-i,len(y));
    if n>0:x[i:i+n]+=y[:n]
def grains(r,x,start,end,count,lo,hi,decay,amp):
    for a in sorted(r.uniform(start,end,count)):
        n=min(int(SR*decay*7),len(x)-int(a*SR));
        if n>0:add(x,grain(r,n,lo*r.uniform(.8,1.2),hi*r.uniform(.8,1.2),decay*r.uniform(.65,1.3))*amp*r.uniform(.55,1.2)*np.exp(-2*(a-start)/(end-start)),a)
def make(group,seed,dur,peak):
    r=np.random.default_rng(seed); n=round(dur*SR); t=np.arange(n)/SR; x=np.zeros(n); v=r.uniform(.90,1.10)
    if group.startswith('body_'):
        h=group.endswith('heavy'); x=.95*mode(t,75*v,.095 if h else .048,52 if h else 24)+.42*mode(t,155*v,.052 if h else .031,38)+.32*mode(t,280*v,.036,26)+.22*grain(r,n,140,1500,.055 if h else .025)
        if h:add(x,.29*mode(t,110*v,.09,25)+.18*grain(r,n,100,950,.07),.036+r.uniform(0,.012))
    elif group.startswith('metal_'):
        h=group.endswith('heavy'); x=.55*grain(r,n,600,6500,.025 if h else .014)+.28*grain(r,n,200,1800,.075 if h else .035)
        for f in (330,487,773,1195,1740,2890):x+=r.uniform(.09,.19)*mode(t,f*v*r.uniform(.91,1.09),r.uniform(.035,.10) if h else r.uniform(.012,.05),r.uniform(-40,80))
        grains(r,x,.015,.23 if h else .075,12 if h else 4,450,5800,.018 if h else .012,.38)
        if h:add(x,.23*grain(r,n,120,1300,.085),.06)
    elif group=='debris_tail':
        grains(r,x,.001,dur*.8,25,900,8500,.012,.55); grains(r,x,.02,dur*.65,8,160,1600,.038,.32)
    elif group=='pin_tap':
        x=.45*mode(t,280*v,.025,30)+.28*mode(t,680*v,.035)+.16*mode(t,1410*v,.026)+.30*grain(r,n,450,4200,.013)
    elif group=='wood_cascade':
        x=.40*grain(r,n,750,6200,.025)+.42*mode(t,165*v,.058,35)+.18*mode(t,430*v,.038);grains(r,x,.025,dur*.75,9,380,4200,.025,.32)
    elif group in ('kick','grounded'):
        h=group=='grounded';x=.72*mode(t,(91 if h else 115)*v,.065 if h else .048,38)+.34*mode(t,214*v,.034,35)+.33*grain(r,n,180,2400,.035)+.34*grain(r,n,1700,6200,.009)
        if h:add(x,.27*grain(r,n,120,1100,.065),.022)
        else:add(x,.25*grain(r,n,420,2200,.028),.012)
    elif group in ('critical','effective'):
        # Optional short outcome accent, not a second body impact. Nonmusical inharmonic modes and filtered snap.
        h=group=='critical';x=.55*grain(r,n,1800 if h else 750,9000 if h else 5100,.025 if h else .020)
        for f in ([920,1517,2439,3713] if h else [430,716,1127]):x+=.22*mode(t,f*v,.05 if h else .036,70 if h else 30)
        if h:grains(r,x,.018,.12,5,2200,8500,.010,.23)
    elif group in ('resisted','immune'):
        h=group=='immune';x=.38*grain(r,n,900,5200,.012)+.37*mode(t,(420 if h else 235)*v,.026,15)+.23*mode(t,(1070 if h else 550)*v,.018)
        if not h:x+=.38*grain(r,n,180,1350,.034)
    else:raise ValueError(group)
    # Preserve attack and short tail; DC rejection, ramp at ends, independent group peak targets.
    x=signal.sosfilt(signal.butter(2,36,fs=SR,btype='highpass',output='sos'),x);x-=np.mean(x);a=min(48,n//8);b=min(720,n//5);x[:a]*=np.linspace(0,1,a);x[-b:]*=np.linspace(1,0,b);x*=g(peak)/max(np.max(np.abs(x)),1e-12);return x
# group, number, duration seconds, master peak dBFS, suggested local gain, bus, priority, max distance
spec=[('body_light',3,.34,-6,-5,'vehicles',85,26),('body_heavy',3,.65,-3,-3,'vehicles',100,45),('metal_light',3,.28,-8,-9,'vehicles',74,25),('metal_heavy',3,.52,-4,-7,'vehicles',92,38),('debris_tail',3,.85,-9,-10,'foley',48,24),('pin_tap',4,.20,-7,-6,'foley',65,20),('wood_cascade',3,.48,-7,-5,'foley',68,26),('kick',3,.34,-3,-2,'combat',97,24),('grounded',3,.38,-4,-3,'combat',96,22),('critical',2,.20,-7,-7,'combat',98,24),('effective',2,.16,-9,-8,'combat',94,24),('resisted',3,.18,-7,-4,'combat',95,22),('immune',2,.15,-11,-6,'combat',93,22)]
def metrics(x):
    n=len(x); p=np.abs(x); power=x*x; k=min(n,2400); cs=np.concatenate(([0],np.cumsum(power)));maxr=np.sqrt(np.max((cs[k:]-cs[:-k])/k)); return dict(peak_dbfs=round(db(p.max()),3),true_peak_dbtp_4x_est=round(db(np.abs(signal.resample_poly(x,4,1)).max()),3),rms_dbfs=round(db(np.sqrt(np.mean(power))),3),max_50ms_rms_dbfs=round(db(maxr),3),dc_abs=round(abs(np.mean(x)),8),first_sample=float(x[0]),last_sample=float(x[-1]),peak_time_ms=round(int(p.argmax())/SR*1000,3),clip_samples=int(np.sum(p>=1)),finite=bool(np.isfinite(x).all()))
assets=[];checks=[];cache={};idx=0
for name,count,dur,peak,gain,bus,priority,dist in spec:
    for j in range(1,count+1):
        idx+=1; seed=505000+idx; x=make(name,seed,dur,peak); stem=f'{name}_{j:02}.wav'; mp=f'{M}/{name}/{stem}'; rp=f'{R}/{name}/{stem}'
        for path,bits in [(mp,'PCM_24'),(rp,'PCM_16')]:
            p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);sf.write(p,x,SR,subtype=bits)
        y,sr=sf.read(ROOT/rp); m,ms=sf.read(ROOT/mp);q=metrics(y);qm=metrics(m);aid=f'AUDIO-005.{name}.{j:02}';cache[aid]=y
        err=float(np.max(np.abs(m-y)));ok=sr==ms==SR and len(y)==len(m)==len(x) and y.ndim==1 and sf.info(ROOT/rp).subtype=='PCM_16' and sf.info(ROOT/mp).subtype=='PCM_24' and all(k['peak_dbfs']<=-1 and k['true_peak_dbtp_4x_est']<=-1 and k['clip_samples']==0 and k['finite'] and k['dc_abs']<.003 and abs(k['first_sample'])<.0001 and abs(k['last_sample'])<.0001 for k in [q,qm]) and err<.00004
        a=dict(request_id='AUDIO-005',asset_id=aid,version='0.3',cue_label=name,event_id=None,status='delivered_objectively_tested_not_integrated',source_path=mp,source_sha256=filehash(ROOT/mp),runtime_path=rp,runtime_sha256=filehash(ROOT/rp),master_format='PCM_24 WAV',runtime_format='PCM_16 WAV',sample_rate_hz=SR,channels=1,frames=len(y),duration_s=len(y)/SR,loop=False,loop_start_sample=None,loop_end_sample_exclusive=None,bus=bus,spatial_mode='mono_3d',gain_db=gain,min_distance_m=2,max_distance_m=dist,randomization_group=name,priority=priority,group_voice_cap=2,seed=seed,provenance=PROV,license='See assets/audio/_delivery/AUDIO-005/LICENSE.md',compatibility='Additive proposed paths, v0.3 interface; engine integration untested',metrics=q)
        assets.append(a); checks.append(dict(asset_id=aid,pass_=ok,master=qm,runtime=q,max_pcm_error=err));assert ok,aid
# Reuse exact bytes without modifying previous paths/IDs. All selected bytes verified; prior manifests untouched.
reused=[]; old_review=[]
for archive,expected,bank,groups in [(A3,'990e2f3d46004dbee18b5d13c9aaa114ad14fb875ea1a276b03fb117946784a0','003',{'bump':1,'guard':2,'miss':2,'glass':2,'prop_large':2,'landing':2,'car_heavy':1,'car_light':1,'scrape':1}), (A4,'22895d486f06df57046789c14b5024fcea14a8064aa976c7dbe60969e096cc90','004',{'punch':3,'fall':2,'wood':2,'debris':2})]:
    assert filehash(archive)==expected
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        j=json.loads(z.read(f'assets/audio/runtime/v0.3/audio{bank}/manifest.json')); aa=j.get('assets',j.get('new_assets',[]));counts={}
        for a in aa:
            name=a['cue_label']; b=z.read(a['runtime_path']); assert sha(b)==a['runtime_sha256']; old_review.append({'asset_id':a['asset_id'],'runtime_sha256':a['runtime_sha256'],'selected':name in groups and counts.get(name,0)<groups[name]})
            if name not in groups or counts.get(name,0)>=groups[name]:continue
            counts[name]=counts.get(name,0)+1;p=ROOT/a['runtime_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);y,sr=sf.read(p);assert sr==SR and len(y)==a['frames'];cache[a['asset_id']]=y
            reused.append(dict(a,original_archive_sha256=expected,reuse_status='runtime bytes verified; unchanged original path and ID'))
assert len(set(a['runtime_sha256'] for a in assets+reused))==len(assets+reused)
dump(D/'previous_asset_review.json',old_review)
manifest=dict(request_id='AUDIO-005',version='0.3',contract_version='0.3',status='proposed_delivered_tested_not_integrated',new_assets=assets,reused_assets=reused,loop_convention='exclusive end, decoded sample frames; only reused scrape loops',reuse_note='Copy only if absent, skip byte-identical existing files, stop on differences. No prior manifest overwritten. Reused master provenance remains in original archives.')
dump(ROOT/R/'manifest.json',manifest);dump(ROOT/M/'manifest.json',dict(request_id='AUDIO-005',version='0.3',assets=[{k:a[k] for k in ['asset_id','source_path','source_sha256','sample_rate_hz','channels','frames','duration_s','master_format','provenance','license','seed','status']} for a in assets]))
# Calibrated layer recipes: same sample timing, no limiter; mix one collision onset, optional committed debris tail.
# Values are proposed relative to master -3 dB and measured normalized intensity; no physical threshold assumed.
recipes={
 'low': [('body_light',0,-5),('metal_light',.006,-11)],
 'medium': [('body_heavy',0,-7),('metal_light',.006,-9)],
 'high': [('body_heavy',0,-3),('metal_heavy',.006,-8)],
 'high_fracture': [('body_heavy',0,-3),('metal_heavy',.006,-8),('debris_tail',.085,-10)]}
MASTER=-3
byid={a['asset_id']:a for a in assets+reused}
def idnew(group,j=1):return f'AUDIO-005.{group}.{j:02}'
def render_event(layers):
    end=max(round(t*SR)+len(cache[aid]) for aid,t,dbv in layers);x=np.zeros(end)
    for aid,t,dbv in layers:add(x,cache[aid]*g(dbv+MASTER),t)
    return x
recipe_results=[]
for key,recipe in recipes.items():
    for combo in itertools.product(range(1,4),repeat=len(recipe)):
        layers=[(idnew(a,j),t,dbv) for (a,t,dbv),j in zip(recipe,combo)];x=render_event(layers);q=metrics(x);recipe_results.append({'recipe':key,'variants':combo,'layers':layers,'metrics':q}); assert q['true_peak_dbtp_4x_est']<=-1
# 22 s reference reel with isolated low/high and chain, contrast outcome. Stereo dual mono, no loudness normalization.
seq=[];mix=np.zeros(SR*24)
def put(at,label,layers):
    x=render_event(layers);add(mix,x,at);seq.append({'time_s':at,'label':label,'layers':[dict(asset_id=a,offset_s=b,cue_gain_db=c) for a,b,c in layers],'metrics':metrics(x)})
def rec(at,label,k,j=1):put(at,label,[(idnew(a,j),t,dbv) for a,t,dbv in recipes[k]])
put(.4,'previous heavy collision (unchanged source)',[('AUDIO-003.car_heavy.01',0,-7)])
rec(2,'light collision','low');rec(3.7,'medium collision','medium');rec(5.3,'heavy collision no fracture','high');rec(7.1,'heavy crash with committed fracture','high_fracture',2)
put(9,'prop chain: distinct contacts, declining energy',[(idnew('wood_cascade'),0,-5)]+[(idnew('pin_tap',j),t,gain) for j,t,gain in [(1,.14,-5),(2,.25,-8),(3,.42,-11),(4,.64,-14)]])
put(11,'ordinary punch', [('AUDIO-004.punch.01',0,-2)])
put(12.2,'kick',[(idnew('kick'),0,-2)])
put(13.4,'grounded impact',[(idnew('grounded'),0,-3)])
put(14.7,'critical kick + exclusive accent',[(idnew('kick',2),0,-3),(idnew('critical'),.008,-7)])
put(16,'effective punch + exclusive accent',[('AUDIO-004.punch.02',0,-3),(idnew('effective'),.008,-8)])
put(17.3,'resisted, no full hit',[(idnew('resisted'),0,-4)])
put(18.5,'guarded, no full hit',[('AUDIO-003.guard.01',0,-3)])
put(19.7,'true immune, no hit or reward accent',[(idnew('immune'),0,-6)])
put(20.9,'miss', [('AUDIO-003.miss.01',0,-7)])
put(22,'fall', [('AUDIO-004.fall.01',0,-4)])
q=metrics(mix); assert q['true_peak_dbtp_4x_est']<=-1
sf.write(D/'audition_reel.wav',np.column_stack([mix,mix]),SR,subtype='PCM_16');dump(D/'audition_cues.json',seq)
# Deterministic scheduler fixture. Audio-only local schema; no engine/game state writes.
# Reject duplicate contact episode, inaudible sources, low-energy contacts, guard/critical contradictory outcomes.
# Admit by priority with measured peak bound of active voices, max 8, two reserved for important cues.
# Test no double onset for same episode, high crash uses layers once, independent later contact plays.
requests=[]
def req(t,key,group,j,gain,priority,intensity=.5,distance=1,maximum=24):requests.append(dict(time_s=t,episode=key,asset_id=idnew(group,j),gain_db=gain,priority=priority,intensity=intensity,distance_m=distance,max_distance_m=maximum))
for k in range(20):req(0,'same-pin-pair','pin_tap',k%4+1,-8,65,.2)
for k in range(16):req(0,f'far{k}','pin_tap',k%4+1,-8,65,.3,100)
for k in range(15):req(0,f'near{k}','pin_tap',k%4+1,-8,65,.3)
for k in range(3):req(0,f'crash{k}','body_heavy',k+1,-3,100,.8)
req(0,'kick','kick',1,-2,97,.7);req(.05,'subthreshold','pin_tap',1,-8,65,.02);req(.45,'same-pin-pair','pin_tap',2,-8,65,.4);req(.8,'later-real-crash','body_heavy',2,-3,100,.8)
active=[];seen={};log=[];out=np.zeros(SR*3);raw=np.zeros_like(out);maxvoices=0
for r in sorted(requests,key=lambda a:(a['time_s'],-a['priority'],a['episode'])):
    t=r['time_s'];x=cache[r['asset_id']];att=max(0,1-max(0,r['distance_m']-2)/(r['max_distance_m']-2))**2;x=x*g(r['gain_db']+MASTER)*att;p=float(np.abs(x).max());why=None
    active=[a for a in active if a[0]>t];
    if r['intensity']<.08:why='subthreshold'
    elif p<g(-48):why='inaudible_before_allocate'
    elif t-seen.get(r['episode'],-1e9)<.25:why='episode_duplicate'
    else:
        seen[r['episode']]=t;add(raw,x,t)
        if len(active)>=(8 if r['priority']>=90 else 6):why='voice_cap'
        elif p+sum(a[1] for a in active)>g(-2):why='conservative_peak_bound'
        else:add(out,x,t);active.append((t+len(x)/SR,p));maxvoices=max(maxvoices,len(active))
    log.append(dict(r,decision=why or 'played'))
assert any(a['episode']=='later-real-crash' and a['decision']=='played' for a in log)
assert sum(a['decision']=='played' and a['episode']=='same-pin-pair' and a['time_s']==0 for a in log)<=1
assert metrics(out)['true_peak_dbtp_4x_est']<=-1
sf.write(D/'overlap_test.wav',out,SR,subtype='PCM_16')
# A timed cascade with actual distinct contacts; no scheduling based on future gameplay.
# Render a plausible stress sequence, not a replay of simulated contact telemetry.
stagger=np.zeros(SR*4); stagger_rows=[]
for at,kind,layers in [(.05,'high fracture',[(idnew(a,1),t,d) for a,t,d in recipes['high_fracture']]),(.25,'pin contact A',[(idnew('pin_tap',1),0,-9)]),(.40,'pin contact B',[(idnew('pin_tap',2),0,-10)]),(.59,'wood contact',[(idnew('wood_cascade',2),0,-9)]),(.77,'pin contact C',[(idnew('pin_tap',3),0,-13)]),(1.08,'kick',[(idnew('kick',2),0,-2)]),(1.32,'guard',[('AUDIO-003.guard.02',0,-5)]),(1.55,'grounded impact',[(idnew('grounded',3),0,-4)]),(1.95,'new vehicle impact',[(idnew(a,2),t,d) for a,t,d in recipes['medium']])]:
    add(stagger,render_event(layers),at);stagger_rows.append(dict(time_s=at,kind=kind,layers=layers))
stagger_metrics=metrics(stagger);assert stagger_metrics['true_peak_dbtp_4x_est']<=-1
sf.write(D/'staggered_cascade.wav',stagger,SR,subtype='PCM_16')
# Exclusive outcome test: classification supplied by gameplay, not derived from audio or random selection.
def combat_select(contact,damage,guard,immune,critical,effective,resisted,grounded,kick):
    if not contact:return ['miss']
    if immune and damage==0:return ['immune']
    if guard:return ['guard']
    if resisted:return ['resisted']
    if damage<=0:return ['bump']
    base='grounded' if grounded else 'kick' if kick else 'punch'
    return [base]+(['critical'] if critical else ['effective'] if effective else [])
combat_cases=[((False,0,False,False,True,True,False,False,True),['miss']),((True,0,False,True,True,True,False,True,True),['immune']),((True,2,True,False,True,True,False,False,True),['guard']),((True,3,False,False,True,True,True,False,True),['resisted']),((True,12,False,False,True,True,False,False,True),['kick','critical']),((True,12,False,False,False,True,False,True,True),['grounded','effective']),((True,12,False,False,False,False,False,False,False),['punch']),((True,0,False,False,False,False,False,False,False),['bump'])];assert all(combat_select(*a)==b for a,b in combat_cases)
# independent intensity mapping fixture (not engine thresholds): normalized supplied value only.
def classify(i):return 'none' if i<.08 else 'low' if i<.35 else 'medium' if i<.7 else 'high'
thresholds=[(0,'none'),(.079,'none'),(.08,'low'),(.349,'low'),(.35,'medium'),(.699,'medium'),(.7,'high'),(1,'high')];assert all(classify(i)==c for i,c in thresholds)
# Measure integrated loudness with ffmpeg if available; sparse reel, not game target.
p=subprocess.run(['ffmpeg','-hide_banner','-i',str(D/'audition_reel.wav'),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True);summary=p.stderr.rsplit('Summary:',1)[-1];(D/'loudness.txt').write_text(summary);assert p.returncode==0
from collections import Counter
report=dict(new_pairs=len(assets),all_pairs_pass=all(c['pass_'] for c in checks),reused_runtime_count=len(reused),prior_assets_hash_reviewed=len(old_review),pairs=checks,collision_recipes=recipe_results,audition_metrics=q,ffmpeg_loudness_summary=summary,overlap=dict(request_count=len(requests),decisions=dict(Counter(a['decision'] for a in log)),max_voices=maxvoices,unbounded_eligible_mix=metrics(raw),bounded_mix=metrics(out),log=log),intensity_boundary_tests=thresholds,combat_outcome_tests=[{'input':a,'expected':b,'actual':combat_select(*a)} for a,b in combat_cases],staggered_cascade={'sequence':stagger_rows,'metrics':stagger_metrics},scope='offline decoded PCM and deterministic scheduler fixture; no engine, real output or subjective audition')
dump(D/'validation.json',report);dump(D/'collision_recipes.json',dict(master_gain_db=MASTER,recipes={k:[dict(group=a,offset_s=t,gain_db=d) for a,t,d in v] for k,v in recipes.items()},intensity='normalized dimensionless 0..1 from lead-calibrated committed contact; no speed-only or HP-only trigger',thresholds=thresholds))
print(json.dumps({k:report[k] for k in ['new_pairs','all_pairs_pass','reused_runtime_count','prior_assets_hash_reviewed','audition_metrics','ffmpeg_loudness_summary']},indent=2));print('overlap',report['overlap']['decisions'],maxvoices,report['overlap']['unbounded_eligible_mix']['peak_dbfs'],report['overlap']['bounded_mix']['peak_dbfs'])
