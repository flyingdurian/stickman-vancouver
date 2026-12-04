from pathlib import Path
import io, json, hashlib, zipfile, math, sys, shutil
import numpy as np
from scipy import signal
import soundfile as sf
SR=48000
BASE=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
ROOT=Path(sys.argv[2]) if len(sys.argv)>2 else BASE/'audio004'
D=ROOT/'assets/audio/_delivery/AUDIO-004'; D.mkdir(parents=True,exist_ok=True)
M='assets/audio/toybox/v0.3'; R='assets/audio/runtime/v0.3/audio004'
sha=lambda b:hashlib.sha256(b).hexdigest()
db=lambda a:float(20*np.log10(max(float(a),1e-12)))
lin=lambda d:10**(d/20)
def put(p,b):
 p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def js(p,a):put(p,(json.dumps(a,indent=2,allow_nan=False)+'\n').encode())
def wav(p,x,sub):
 p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);sf.write(p,x,SR,subtype=sub)
def metrics(x):
 x=np.asarray(x); n=len(x); w=2400; y=x if x.ndim==1 else np.mean(x*x,axis=1)**.5
 r=np.convolve(y*y,np.ones(w)/w,'valid') if n>=w else np.array([np.mean(y*y)])
 return dict(peak_dbfs=round(db(np.max(abs(x))),3),true_peak_dbtp_4x_est=round(db(np.max(abs(signal.resample_poly(x,4,1,axis=0)))),3),rms_dbfs=round(db(np.sqrt(np.mean(x*x))),3),max_50ms_rms_dbfs=round(db(np.sqrt(max(r))),3),dc_max_abs=round(float(np.max(abs(np.mean(x,axis=0)))),7),clip_samples=int(np.count_nonzero(abs(x)>=1)),finite=bool(np.isfinite(x).all()))
def read(p):return sf.read(ROOT/p,always_2d=False)[0]
def noise(n,lo,hi,rng):
 return signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),rng.standard_normal(n))
def ring(t,f,decay):return np.sin(2*np.pi*f*t)*np.exp(-t/decay)
def pulse(t,attack,decay):return (1-np.exp(-t/attack))*np.exp(-t/decay)
def grain(x,start,part):
 i=int(start*SR);n=min(len(part),len(x)-i)
 if n>0:x[i:i+n]+=part[:n]
def make(kind,i):
 rng=np.random.default_rng(404000+100*groups.index(kind)+i); dur={'punch':.34,'guard':.28,'fall':.62,'wood':.65,'debris':.85,'pickup':.27,'equip':.38,'shop':.46,'toy':.58}[kind];t=np.arange(int(SR*dur))/SR; n=len(t);x=np.zeros(n);j=rng.uniform(.85,1.15)
 if kind=='punch':
  x=.95*ring(t,117*j,.078)+.48*ring(t,202*j,.048)+.60*noise(n,180,1250,rng)*pulse(t,.001,.060)+.95*noise(n,1000,5200,rng)*pulse(t,.0005,.014);x+=.22*noise(n,400,2800,rng)*pulse(t,.013,.10)
 elif kind=='guard':
  x=.65*ring(t,185*j,.049)+.36*ring(t,415*j,.025)+1.1*noise(n,480,3800,rng)*pulse(t,.0006,.034)+.32*noise(n,1600,8000,rng)*pulse(t,.0004,.009)
 elif kind=='fall':
  x=.95*ring(t,69*j,.11)+.55*noise(n,85,650,rng)*pulse(t,.003,.12)+.55*noise(n,600,2200,rng)*pulse(t,.001,.05);grain(x,.12*j,.4*noise(n,120,1400,rng)*pulse(t,.002,.09));grain(x,.24*j,.22*noise(n,300,3500,rng)*pulse(t,.008,.12))
 elif kind=='wood':
  x=.6*ring(t,160*j,.08)+.9*noise(n,550,5500,rng)*pulse(t,.0006,.025)
  for k in range(9):
   st=.025+k*.036*rng.uniform(.8,1.2);f=rng.uniform(450,1750);grain(x,st,(.55*noise(n,300,5000,rng)*pulse(t,.0006,.013)+.22*ring(t,f,.03))*np.exp(-k/5))
 elif kind=='debris':
  for k in range(18):
   st=.012+k*.036*rng.uniform(.8,1.2); f=rng.uniform(300,3500);grain(x,st,(.26*ring(t,f,.025)+.55*noise(n,700,6500,rng)*pulse(t,.001,.015))*np.exp(-k/7))
  x+=.2*noise(n,120,1100,rng)*pulse(t,.004,.12)
 elif kind=='pickup':
  x=.55*ring(t,880*j,.06)+.35*ring(t,1320*j,.055)+.23*noise(n,1600,6500,rng)*pulse(t,.001,.012);grain(x,.065,.42*ring(t,1760*j,.06))
 elif kind=='equip':
  x=.65*noise(n,200,2500,rng)*pulse(t,.003,.05)+.28*ring(t,280*j,.04);grain(x,.095,.7*noise(n,700,4500,rng)*pulse(t,.001,.03)+.55*ring(t,540*j,.055))
 elif kind=='shop':
  for k,f in enumerate([523.25,659.25,783.99]):grain(x,k*.07*j,.52*ring(t,f*j,.085)+.18*ring(t,2*f*j,.055))
 elif kind=='toy':
  # fictional springy exaggerated physics toy, no real weapon imitation
  ph=2*np.pi*np.cumsum(100+510*np.exp(-t/.085)*j)/SR;x=.73*np.sin(ph)*pulse(t,.002,.13)+.38*noise(n,200,2400,rng)*pulse(t,.002,.065);grain(x,.11,.6*ring(t,95*j,.095)+.45*noise(n,400,3800,rng)*pulse(t,.001,.06))
 x=signal.sosfilt(signal.butter(2,35,btype='highpass',fs=SR,output='sos'),x);x[:96]*=np.linspace(0,1,96);x[-720:]*=np.linspace(1,0,720);x-=np.mean(x);x[:96]*=np.linspace(0,1,96);x[-720:]*=np.linspace(1,0,720)
 target={'punch':-3,'guard':-4,'fall':-3,'wood':-4,'debris':-7,'pickup':-8,'equip':-7,'shop':-8,'toy':-3}[kind];x*=lin(target)/max(abs(x));return x
archives={}
for k,name,want in [('003','STICKMAN_VANCOUVER_AUDIO-003_v0.3.zip','990e2f3d46004dbee18b5d13c9aaa114ad14fb875ea1a276b03fb117946784a0'),('002','STICKMAN_VANCOUVER_AUDIO-002_runtime.zip','1ffea647690855dcddb29a60b676d495774185ce566f087aa12fae19004b3ad1')]:
 p=BASE/name;assert sha(p.read_bytes())==want;z=zipfile.ZipFile(p);assert z.testzip() is None;archives[k]=z
z=archives['003'];old=json.loads(z.read('assets/audio/runtime/v0.3/audio003/manifest.json'));review=[]; by={}
for a in old['assets']:
 b=z.read(a['runtime_path']);assert sha(b)==a['runtime_sha256'];assert sha(z.read(a['source_path']))==a['source_sha256'];x,sr=sf.read(io.BytesIO(b)); assert sr==SR;review.append({'asset_id':a['asset_id'],'path':a['runtime_path'],'original_gain_db':a['gain_db'],'metrics':metrics(x)});by.setdefault(a['cue_label'],[]).append(a)
assert len(review)==49
# new paths and labels are proposals, not shared event definitions
counts={'punch':3,'guard':2,'fall':2,'wood':3,'debris':3,'pickup':2,'equip':2,'shop':2,'toy':3};groups=list(counts)
settings={'punch':(-2,95,3,'combat',2,24),'guard':(-3,93,3,'combat',2,22),'fall':(-4,86,3,'combat',2,22),'wood':(-5,82,3,'foley',2,28),'debris':(-10,35,2,'foley',1,18),'pickup':(-5,90,1,'ui',0,0),'equip':(-4,89,1,'ui',0,0),'shop':(-5,90,1,'ui',0,0),'toy':(-4,92,2,'combat',2,25)}
assets=[];checks=[]
for k,c in counts.items():
 for i in range(1,c+1):
  x=make(k,i);name=f'{k}_{i:02}.wav';mp=f'{M}/{k}/{name}';rp=f'{R}/{k}/{name}';wav(mp,x,'PCM_24');wav(rp,read(mp),'PCM_16');a=read(mp);b=read(rp);me=metrics(b);mm=metrics(a);g,pr,cap,bus,mn,mx=settings[k];assert len(a)==len(b) and max(abs(a-b))<=1/32768+1e-7 and me['finite'] and me['clip_samples']==0 and me['true_peak_dbtp_4x_est']<=-1 and me['dc_max_abs']<.001 and abs(b[0])<.001 and abs(b[-1])<.001
  aid=f'AUDIO-004.{k}.{i:02}';rec=dict(request_id='AUDIO-004',asset_id=aid,version='0.3',cue_label=k,event_id=None,source_path=mp,source_sha256=sha((ROOT/mp).read_bytes()),runtime_path=rp,runtime_sha256=sha((ROOT/rp).read_bytes()),sample_rate_hz=SR,channels=1,frames=len(b),duration_s=len(b)/SR,loop=False,loop_start_sample=None,loop_end_sample_exclusive=None,bus=bus,gain_db=g,randomization_group=k,min_distance_m=mn,max_distance_m=mx,spatial_mode='nonspatial' if bus=='ui' else 'mono_3d',priority=pr,group_voice_cap=cap,provenance='Original seeded numerical synthesis; no external source recordings or music.',license='See LICENSE.md',status='delivered_objectively_tested_not_integrated',compatibility='Proposed additive v0.3 path; PCM24 master, PCM16 runtime.',metrics=me);assets.append(rec);checks.append({'id':aid,'master':mm,'runtime':me,'max_quantization_error':float(max(abs(a-b))),'passed':True})
# original byte reuse; keep exact paths and IDs, override gain in profile only
reuse_groups={'contact':4,'guard':4,'landing':3,'miss':4,'glass':3,'car_light':2,'car_heavy':2,'prop_small':1,'prop_large':1,'crowd_murmur':1,'crowd_shuffle':1,'crowd_festival':1}
reuse=[]
for group,count in reuse_groups.items():
 for a in by[group][:count]:
  b=z.read(a['runtime_path']);put(a['runtime_path'],b);r=dict(a);r['original_gain_db']=a['gain_db'];r['gain_db']={'contact':-2,'guard':-3,'landing':-4,'miss':-7,'glass':-3,'car_light':-5,'car_heavy':-4,'prop_small':-9,'prop_large':-6,'crowd_murmur':-13,'crowd_shuffle':-17,'crowd_festival':-17}[group];r['status']='reused_byte_identical_runtime_from_AUDIO-003';r['metrics']=next(v['metrics'] for v in review if v['asset_id']==a['asset_id']);reuse.append(r)
# exact earlier audio compared, no master alteration
old_metrics=[]
for i in range(1,4):
 p=f'assets/audio/runtime/v0.3/combat/impact_{i:02}.wav';x,sr=sf.read(io.BytesIO(archives['002'].read(p)));m=metrics(x);old_metrics.append({'path':p,'source':m,'old_close_peak_dbfs':round(m['peak_dbfs']-6+db(.42),3),'old_close_rms_dbfs':round(m['rms_dbfs']-6+db(.42),3)})
manifest={'request_id':'AUDIO-004','version':'0.3','contract_version':'0.3','status':'proposed_additive_paths_not_integrated','master_format':'48 kHz PCM24 WAV','runtime_format':'48 kHz PCM16 WAV','new_assets':assets,'reused_assets':reuse,'reuse_note':'Existing runtime copies included at original paths only; compare hashes and skip existing identical files. Original master provenance in verified AUDIO-003 archive; no old master changes. All 49 previous entries reviewed. Local cue labels not new shared event IDs.','loop_convention':'exclusive end in decoded 48 kHz frames'}
js(f'{R}/manifest.json',manifest);js(f'{M}/manifest.json',{'request_id':'AUDIO-004','version':'0.3','assets':[{k:a[k] for k in ['asset_id','source_path','source_sha256','frames','duration_s','channels','sample_rate_hz','provenance','license']} for a in assets]});js(str(D.relative_to(ROOT)/'asset_review.json'),{'prior_archive_sha256':'990e2f3d46004dbee18b5d13c9aaa114ad14fb875ea1a276b03fb117946784a0','prior_49':review,'legacy_002_hit_comparison':old_metrics})
# offline reference mix; fixed gains, explicit attenuation, deterministic priority, no hidden limiting
allassets={a['asset_id']:a for a in assets+reuse};master_db=-3
# schedule (time,id,distance,priority): separate clear cues + controlled overlaps
seq=[(1,'AUDIO-004.punch.01',1),(2.4,'AUDIO-003.contact.02',1),(3.6,'AUDIO-004.guard.01',1),(4.8,'AUDIO-003.miss.01',1),(6,'AUDIO-004.fall.01',1),(7.5,'AUDIO-003.glass.01',1),(9,'AUDIO-004.wood.01',1),(9.18,'AUDIO-004.debris.01',2),(10.7,'AUDIO-003.car_heavy.01',3),(12,'AUDIO-004.pickup.01',0),(13,'AUDIO-004.equip.01',0),(14,'AUDIO-004.shop.01',0),(15.3,'AUDIO-004.toy.01',1),(17,'AUDIO-004.punch.02',1),(17.03,'AUDIO-003.glass.02',3),(17.10,'AUDIO-004.debris.02',4),(18.5,'AUDIO-004.punch.03',12)]
def atten(a,d):
 if a['spatial_mode'] in ('nonspatial','stereo_bed','stereo_2d') or a['bus']=='ui':return 1.
 mn=a['min_distance_m'];mx=a['max_distance_m'];return max(0,1-max(0,d-mn)/max(mx-mn,.01))**2
# use stereo crowd bed as background, fixed gain and 5dB ducking around high priority cues
T=20;mix=np.zeros((T*SR,2));bed=np.zeros_like(mix);du=np.ones(len(mix));cue_rows=[]
for g in ('crowd_murmur','crowd_shuffle','crowd_festival'):
 a=next(a for a in reuse if a['cue_label']==g);x=read(a['runtime_path']);x=x[a['loop_start_sample']:a['loop_end_sample_exclusive']];x=np.tile(x,(math.ceil(len(mix)/len(x)),1))[:len(mix)];bed+=x*lin(a['gain_db']+master_db)
for t,aid,d in seq:
 a=allassets[aid];x=read(a['runtime_path']);at=atten(a,d);g=a['gain_db']+master_db; y=x*lin(g)*at; idx=int(t*SR);mix[idx:idx+len(y)]+=np.column_stack([y,y]);cue_rows.append({'time_s':t,'asset_id':aid,'distance_m':d,'gain_db':a['gain_db'],'master_db':master_db,'attenuation':at,'isolated':metrics(y)})
 if a['bus'] in ('combat','vehicles') or a['cue_label'] in ('glass','wood'):
  start=max(0,idx-960);end=min(len(du),idx+len(y)+12000);env=np.ones(end-start)*lin(-5);attack=min(960,len(env));release=min(12000,len(env)-attack);env[:attack]=np.linspace(1,lin(-5),attack);env[-release:]=np.linspace(lin(-5),1,release);du[start:end]=np.minimum(du[start:end],env)
mix+=bed*du[:,None];mix[:480]*=np.linspace(0,1,480)[:,None];mix[-2400:]*=np.linspace(1,0,2400)[:,None];mm=metrics(mix);assert mm['true_peak_dbtp_4x_est']<=-1,mm
wav(str(D.relative_to(ROOT)/'calibration_reel.wav'),mix,'PCM_16');js(str(D.relative_to(ROOT)/'calibration_sequence.json'),{'description':'Offline gain reference, duplicated mono center (not panner emulation); crowd layers stereo, no compressor or limiter; 5 dB duck with 20 ms attack and 250 ms release. Not actual engine output.','master_db':master_db,'cue_events':cue_rows,'mix':mm,'background_unducked':metrics(bed),'background_ducked':metrics(bed*du[:,None])})
# simultaneous event stress reference: filter distant before voice selection; reserve local critical; cap 8 physical, group 2, then headroom trim lower priority as needed
candidates=[(a['asset_id'],d) for a in assets for d in (1,8,60)] + [('AUDIO-003.car_heavy.01',2)]*12
eligible=[];silent=0
for aid,d in candidates:
 a=allassets[aid];at=atten(a,d);gain=lin(a['gain_db']+master_db)*at;pk=lin(a['metrics']['peak_dbfs'])*gain
 if pk<lin(-48):silent+=1;continue
 eligible.append((aid,d,gain,pk,a['priority']))
eligible.sort(key=lambda x:(-x[4],x[1],x[0]));picked=[];group_ct={};peak_bound=lin(-2)-.03;used=0
for aid,d,g,pk,pr in eligible:
 a=allassets[aid];group=a['cue_label'];cap=min(2,a.get('group_voice_cap',2));
 if len(picked)>=8 or group_ct.get(group,0)>=cap:continue
 available=peak_bound-used
 if available<lin(-30):continue
 trim=min(1,available/pk)
 if trim<lin(-12):continue
 picked.append({'id':aid,'distance_m':d,'gain_linear':g*trim,'peak_bound':pk*trim,'priority':pr,'headroom_trim_db':db(trim)});used+=pk*trim;group_ct[group]=group_ct.get(group,0)+1
stress=np.zeros(2*SR);raw=np.zeros(2*SR)
for aid,d,g,pk,pr in eligible:
 x=read(allassets[aid]['runtime_path']);raw[:len(x)]+=x*g
for a in picked:
 x=read(allassets[a['id']]['runtime_path']);stress[:len(x)]+=x*a['gain_linear']
sm=metrics(stress);assert sm['true_peak_dbtp_4x_est']<=-1 and len(picked)<=8 and all(x<=2 for x in group_ct.values()); assert picked and silent>0
validation={'status':'PASS_objective_only','new_pairs':len(checks),'all_prior_reviewed':len(review),'reuse_count':len(reuse),'checks':checks,'mix':mm,'stress':{'description':'Offline simultaneous synthetic requests, not engine telemetry; raw sum intentionally unclamped; selected mix uses conservative sample peak budget and post-check true peak. No playback/CPU/latency claim.','requests':len(candidates),'silent_rejected_before_allocation':silent,'eligible':len(eligible),'selected':picked,'group_counts':group_ct,'sample_peak_bound_dbfs':db(used),'unbounded_raw':metrics(raw),'bounded':sm},'limitations':['No subjective headphone/speaker audition','No Godot/browser playback or actual runtime mixer test','Offline attenuation and headroom model is a proposal, not a contract','Peak/RMS/50 ms RMS are digital levels, not SPL or perceived loudness']};js(str(D.relative_to(ROOT)/'validation.json'),validation)
print(json.dumps({'new':len(assets),'reused':len(reuse),'mix':mm,'stress':validation['stress'],'legacy':old_metrics,'first_cue':cue_rows[0]},indent=2))
# Gain-only control A/B/C: legacy impact_03 exactly matches QA source peak/RMS; no normalization between segments.
legacy,sr=sf.read(io.BytesIO(archives['002'].read('assets/audio/runtime/v0.3/combat/impact_03.wav')));assert sr==SR
ab=np.zeros((8*SR,2)); abrows=[]
for t,label,x,g in [(1,'A: legacy sample, 0.5B close gain',legacy,-6+db(.42)),(3,'B: identical legacy sample, calibrated gain',legacy,-5),(5,'C: reused AUDIO-003 contact, calibrated gain',read(allassets['AUDIO-003.contact.02']['runtime_path']),-5),(6.5,'D: new punch, calibrated gain',read(allassets['AUDIO-004.punch.01']['runtime_path']),-5)]:
 y=x*lin(g); idx=int(t*SR);ab[idx:idx+len(y)]=np.column_stack([y,y]);abrows.append({'time_s':t,'label':label,'combined_gain_db':g,'metrics':metrics(y)})
wav(str(D.relative_to(ROOT)/'gain_abcd.wav'),ab,'PCM_16');js(str(D.relative_to(ROOT)/'gain_abcd.json'),{'no_loudness_normalization':True,'segments':abrows,'note':'A approximates legacy linear close cue, not exact final 0.5B audio; no attenuation, panning or compressor. B isolates gain-only change; C/D change source. Compare on same device at fixed comfortable volume.'})
# Staggered concurrency fixture: reuse the same sample-bound policy across actual overlapping intervals.
# UI requests are nonspatial; cap counts all one-shots in this fixture.
fixture=[(0,'p1','AUDIO-004.punch.01',1),(.01,'p1','AUDIO-004.punch.01',1),(.02,'distant','AUDIO-004.wood.01',70),(.04,'prop1','AUDIO-004.debris.01',5),(.10,'prop2','AUDIO-004.debris.02',6),(.25,'guard1','AUDIO-004.guard.01',1),(.42,'shop1','AUDIO-004.shop.01',0),(.65,'wood1','AUDIO-004.wood.01',2),(.90,'car1','AUDIO-003.car_heavy.01',3),(1.4,'fall1','AUDIO-004.fall.02',1),(1.5,'glass1','AUDIO-003.glass.02',2),(1.55,'debris3','AUDIO-004.debris.03',4),(2.1,'toy1','AUDIO-004.toy.01',1)]
seen=set();st=np.zeros(4*SR);active=[];trace=[];maxactive=0
for t,event,aid,d in fixture:
 a=allassets[aid];idx=round(t*SR);x=read(a['runtime_path']);active=[v for v in active if v['end']>idx];g=lin(a['gain_db']+master_db)*atten(a,d);pk=max(abs(x))*g;reason=None
 if event in seen:reason='duplicate'
 elif pk<lin(-48):reason='inaudible'
 elif len(active)>=8 or sum(v['group']==a['cue_label'] for v in active)>=min(2,a['group_voice_cap']):reason='cap'
 seen.add(event)
 if reason is None:
  avail=peak_bound-sum(v['pk'] for v in active);trim=min(1,max(0,avail)/pk)
  if trim<lin(-12):reason='headroom'
  else:
   st[idx:idx+len(x)]+=x*g*trim;active.append({'group':a['cue_label'],'end':idx+len(x),'pk':pk*trim});maxactive=max(maxactive,len(active))
 trace.append({'time_s':t,'contact_or_action_id':event,'asset':aid,'distance_m':d,'disposition':reason or 'played','active_after':len(active)})
assert [v['disposition'] for v in trace].count('duplicate')==1 and [v['disposition'] for v in trace].count('inaudible')==1 and maxactive<=8 and metrics(st)['true_peak_dbtp_4x_est']<=-1
validation['staggered_fixture']={'trace':trace,'max_concurrent_one_shots':maxactive,'mix':metrics(st),'note':'Time-ordered fixture; no engine or actual live scheduling test; no background in stress fixtures.'};validation['gain_abcd']=abrows
# Explicit header and hash checks, including prior loop endpoints and unique new bytes.
for a in assets+reuse:
 p=ROOT/a['runtime_path']; inf=sf.info(p);assert inf.samplerate==SR and inf.channels==a['channels'] and inf.frames==a['frames'] and inf.subtype=='PCM_16' and sha(p.read_bytes())==a['runtime_sha256'];
 if a['loop']:assert 0<=a['loop_start_sample']<a['loop_end_sample_exclusive']<=inf.frames
 if a in assets:
  p=ROOT/a['source_path'];inf=sf.info(p);assert inf.samplerate==SR and inf.channels==1 and inf.frames==a['frames'] and inf.subtype=='PCM_24' and sha(p.read_bytes())==a['source_sha256']
assert len(set(a['asset_id'] for a in assets+reuse))==len(assets+reuse) and len(set(a['runtime_sha256'] for a in assets+reuse))==len(assets+reuse)
validation['headers_hashes_and_unique_ids']='PASS';js(str(D.relative_to(ROOT)/'validation.json'),validation)
