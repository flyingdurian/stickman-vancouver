"""AUDIO-006 deterministic original synthesis. Python 3 + numpy scipy soundfile.
Usage: python generate_audio.py OUTPUT_ROOT AUDIO005_ZIP
"""
import sys,json,hashlib,zipfile,itertools,math
from pathlib import Path
import numpy as np, scipy.signal as sig, soundfile as sf
SR=48000; ROOT=Path(sys.argv[1]); OLD=Path(sys.argv[2]); D=ROOT/'assets/audio/_delivery/AUDIO-006'; D.mkdir(parents=True,exist_ok=True)
MASTER='assets/audio/destruction/AUDIO-006/v0.3'; RUN='assets/audio/runtime/AUDIO-006/v0.3'
PROV='Original seeded numerical synthesis; no recordings, music, external samples or voices.'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,default=lambda x:x.item())+'\n')
def db(x):return 20*np.log10(max(float(x),1e-12))
def amp(d):return 10**(d/20)
def time(d):return np.arange(round(d*SR))/SR
def noise(r,t,lo,hi):
 x=sig.sosfilt(sig.butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),r.standard_normal(len(t)));return x/max(np.std(x),1e-8)
def env(t,a=.002,dec=.1):return np.minimum(t/a,1)*np.exp(-t/dec)
def hit(r,t,f=95,dec=.09):
 return .68*np.sin(2*np.pi*(f*t+f*.024*(1-np.exp(-t/.024))))*env(t,.004,dec)+.27*noise(r,t,100,1150)*env(t,.002,dec*.7)+.15*noise(r,t,1500,6200)*env(t,.001,.013)
def ring(r,t,lo,hi,count,dec):
 return sum(r.uniform(.3,1)*np.sin(2*np.pi*r.uniform(lo,hi)*t+r.uniform(0,6.28))*env(t,.001,dec*r.uniform(.5,1.3)) for _ in range(count))/np.sqrt(count)
def add(y,x,at):
 i=round(at*SR);n=min(len(x),len(y)-i)
 if n>0:y[i:i+n]+=x[:n]
def grain(r,y,at,d,lo,hi,a):
 t=time(d);add(y,a*noise(r,t,lo,hi)*env(t,.001,d/4),at)
def periodic_noise(r,n,lo,hi):
 f=np.fft.rfftfreq(n,1/SR);w=(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**4);x=np.fft.irfft(np.fft.rfft(r.standard_normal(n))*w,n);return x/max(np.std(x),1e-8)
def synth(g,d,r):
 t=time(d);y=np.zeros(len(t));loop=g in ('scrape_loop','drag_loop','rattle_loop','sputter_loop')
 if loop:
  n=len(t);phase=2*np.pi*t/d
  if g=='scrape_loop': y=periodic_noise(r,n,350,4800)*(.52+.22*np.sin(phase*7)+.14*np.sin(phase*19))+.18*periodic_noise(r,n,1700,8200)*(.6+.3*np.sin(phase*23))
  elif g=='drag_loop': y=.8*periodic_noise(r,n,85,950)*(.7+.2*np.sin(phase*9))+.3*periodic_noise(r,n,1000,3900)*(.7+.2*np.cos(phase*31))
  elif g=='rattle_loop':
   for j in range(24):
    at=int(r.integers(n));q=time(.075);v=ring(r,q,350,2700,6,.018)+.15*noise(r,q,1200,6000)*env(q,.001,.02);np.add.at(y,(at+np.arange(len(q)))%n,r.uniform(.2,1)*v)
   y+=.08*periodic_noise(r,n,200,1400)
  else:
   # cyclic irregular pulse train; damaged idling mechanical texture, not healthy motor substitute
   for j in range(round(d*27)):
    if r.random()<.21:continue
    at=(round(j*n/round(d*27))+int(r.integers(-90,91)))%n;q=time(.11);v=hit(r,q,r.uniform(47,64),.036);np.add.at(y,(at+np.arange(len(q)))%n,r.uniform(.25,.9)*v)
   y+=.12*periodic_noise(r,n,120,1100)
  # choose a smooth cut from the periodic sequence; no silence or fade at boundary
  y-=np.mean(y); step=np.abs(y-np.roll(y,1)); candidates=np.argsort(step)[:256]; k=min(candidates,key=lambda i: abs(db(np.sqrt(np.mean(y[(i+np.arange(2400))%n]**2)))-db(np.sqrt(np.mean(y[(i-np.arange(1,2401))%n]**2))))); return np.roll(y,-int(k))
 if g.startswith('buckle'):
  k={'buckle_moderate':1,'buckle_severe':2,'buckle_terminal':3}[g];y=.35*hit(r,t,85-9*k,.085+.03*k)
  for j in range(4+3*k):
   at=.008+j*.046*r.uniform(.75,1.3);q=time(.18+.04*k);freq=r.uniform(250,850)/(1+.15*k);v=.44*ring(r,q,freq,2400,7,.055+.013*k)+.22*noise(r,q,180,3700)*env(q,.003,.05);add(y,v*r.uniform(.5,1),at)
  y+=.18*noise(r,t,90,1300)*env(t,.018,.14*k)
 elif g=='glass_crack':
  for j in range(5):grain(r,y,j*.021+r.uniform(0,.013),.06,2100,9700,.7/(1+j*.3))
  y+=.22*ring(r,t,2100,5800,8,.04)
 elif g=='glass_shatter':
  y=.36*noise(r,t,2200,12500)*env(t,.001,.045)+.2*ring(r,t,1600,7200,12,.09)
  for j in range(35):
   at=r.uniform(.012,d*.87);grain(r,y,at,r.uniform(.035,.12),r.uniform(1100,3500),11000,.3*np.exp(-at*3.6)*r.uniform(.5,1.4))
 elif g.startswith('detach'):
  k={'detach_door':1,'detach_hood':.65,'detach_wheel':1.25}[g];y=.52*hit(r,t,75/k,.08*k)+.4*ring(r,t,250/k,2400/k,10,.11*k)
  for j in range(3):
   q=time(.22);add(y,(.26*hit(r,q,110/k,.06)+.18*ring(r,q,300,2200,6,.045))*r.uniform(.65,1),.11+j*.13)
 elif g=='engine_cutout':
  # falling pitch plus irregular dying pulses, no explosion
  for j,at in enumerate([0,.038,.083,.145,.23,.36,.51]):
   q=time(.14);add(y,hit(r,q,75-j*6,.048)*(1-j*.12),at)
  y+=.13*noise(r,t,180,2000)*env(t,.008,.17)
 elif g=='mechanical_fail':
  y=.55*hit(r,t,73,.12)+.37*ring(r,t,180,1800,9,.12)
  for j in range(5):grain(r,y,.04+j*.055,.09,500,4400,.23/(1+j*.2))
 elif g in ('plant_step','weight_shift'):
  y=.65*hit(r,t,110 if g=='plant_step' else 78,.04 if g=='plant_step' else .075)+.25*noise(r,t,420,4100)*env(t,.005,.035 if g=='plant_step' else .085)
  if g=='weight_shift':y+=.15*noise(r,t,160,1800)*env(t,.035,.12)
 elif g=='high_kick':
  y=hit(r,t,89,.115)+.23*noise(r,t,1400,8200)*env(t,.001,.025)+.16*ring(r,t,190,490,5,.07)
 elif g=='launch_accent':
  y=.5*noise(r,t,350,2600)*env(t,.003,.10)+.33*np.sin(2*np.pi*(280*t+340*.065*(1-np.exp(-t/.065))))*env(t,.008,.13)
 elif g in ('finisher_jjk','finisher_jl'):
  # short stylized contact-confirmation accent; not a second physical impact
  f=235 if g=='finisher_jjk' else 355;y=.42*ring(r,t,f,f*2.8,7,.11)+.28*noise(r,t,900,6800)*env(t,.002,.035)+.2*np.sin(2*np.pi*(f*t+100*.04*(1-np.exp(-t/.04))))*env(t,.003,.10)
 else:raise ValueError(g)
 y-=np.mean(y); n=min(round(.015*SR),len(y)//3);y[:n//5]*=np.linspace(0,1,n//5);y[-n:]*=np.linspace(1,0,n);return y
# group, variants, seconds, source peak, bus, suggested gain, priority
SPECS=[('buckle_moderate',3,.52,-5,'vehicles',-8,80),('buckle_severe',3,.78,-4,'vehicles',-6,90),('buckle_terminal',2,1.08,-3.5,'vehicles',-6,94),('glass_crack',3,.24,-8,'vehicles',-8,72),('glass_shatter',3,.88,-5,'vehicles',-7,84),('detach_door',2,.70,-5,'vehicles',-7,86),('detach_hood',2,.66,-6,'vehicles',-8,82),('detach_wheel',2,.83,-4.5,'vehicles',-7,88),('mechanical_fail',2,.58,-5,'vehicles',-7,95),('engine_cutout',2,.85,-6,'vehicles',-6,98),('scrape_loop',2,3,-7,'vehicles',-12,55),('drag_loop',2,3,-8,'vehicles',-12,53),('rattle_loop',2,3,-9,'vehicles',-15,40),('sputter_loop',2,4,-7,'vehicles',-10,65),('plant_step',3,.19,-8,'foley',-9,72),('weight_shift',3,.28,-9,'foley',-10,65),('high_kick',3,.40,-3.5,'combat',-2,100),('launch_accent',2,.36,-7,'combat',-9,90),('finisher_jjk',2,.30,-7,'combat',-9,91),('finisher_jl',2,.28,-7,'combat',-9,91)]
def metrics(x):return {'peak_dbfs':round(db(np.max(np.abs(x))),4),'true_peak_dbtp_est_4x':round(db(np.max(np.abs(sig.resample_poly(x,4,1)))),4),'rms_dbfs':round(db(np.sqrt(np.mean(x*x))),4),'max_50ms_rms_dbfs':round(db(np.sqrt(np.max(sig.fftconvolve(x*x,np.ones(2400)/2400,'valid')))),4) if len(x)>=2400 else None,'dc_abs':float(abs(np.mean(x))), 'clip_samples':int(np.sum(np.abs(x)>=1)), 'peak_time_ms':round(np.argmax(abs(x))*1000/SR,3)}
assets=[];checks=[]; by={}; sounds={};i=0
for g,count,d,pk,bus,gain,pri in SPECS:
 for v in range(1,count+1):
  i+=1;seed=606000+i;r=np.random.default_rng(seed);loop=g.endswith('_loop');y=synth(g,d,r);y*=amp(pk)/np.max(np.abs(y));name=f'{g}_{v:02d}.wav';mp=f'{MASTER}/{g}/{name}';rp=f'{RUN}/{g}/{name}'
  for p,fmt in ((mp,'PCM_24'),(rp,'PCM_16')):
   (ROOT/p).parent.mkdir(parents=True,exist_ok=True);sf.write(ROOT/p,y,SR,subtype=fmt)
  x,sr=sf.read(ROOT/rp);m,ms=sf.read(ROOT/mp);met=metrics(x);mm=metrics(m);seam=None
  if loop:
   seam={'boundary_step':float(abs(x[0]-x[-1])),'step_to_p99':float(abs(x[0]-x[-1])/max(np.quantile(abs(np.diff(x)),.99),1e-9)),'boundary_50ms_rms_delta_db':abs(db(np.sqrt(np.mean(x[:2400]**2)))-db(np.sqrt(np.mean(x[-2400:]**2))))}
  ok=sr==ms==SR and sf.info(ROOT/mp).subtype=='PCM_24' and sf.info(ROOT/rp).subtype=='PCM_16' and len(x)==len(m)==len(y) and x.ndim==1 and np.isfinite(x).all() and np.isfinite(m).all() and max(met['true_peak_dbtp_est_4x'],mm['true_peak_dbtp_est_4x'])<=-1 and max(met['clip_samples'],mm['clip_samples'])==0 and met['dc_abs']<.005 and np.max(abs(x-m))<=1/32768+1e-7 and (seam['step_to_p99']<1.5 and seam['boundary_50ms_rms_delta_db']<6 if loop else max(abs(x[0]),abs(x[-1]))<.00004)
  a={'request_id':'AUDIO-006','asset_id':f'AUDIO-006.{g}.{v:02d}','version':'0.3','cue_label':g,'event_id':None,'status':'delivered_objectively_tested_not_integrated','source_path':mp,'source_sha256':sha((ROOT/mp).read_bytes()),'runtime_path':rp,'runtime_sha256':sha((ROOT/rp).read_bytes()),'master_format':'PCM_24 WAV','runtime_format':'PCM_16 WAV','sample_rate_hz':SR,'channels':1,'frames':len(x),'duration_s':len(x)/SR,'loop':loop,'loop_start_sample':0 if loop else None,'loop_end_sample_exclusive':len(x) if loop else None,'bus':bus,'spatial_mode':'mono_3d','gain_db':gain,'min_distance_m':2,'max_distance_m':32 if bus=='vehicles' else 20,'randomization_group':g,'priority':pri,'group_voice_cap':2,'seed':seed,'provenance':PROV,'license':'assets/audio/_delivery/AUDIO-006/LICENSE.md','compatibility':'v0.3; isolated proposed paths; lead adapter approval and runtime test pending','metrics':met}
  assets.append(a);by.setdefault(g,[]).append(a);sounds[a['asset_id']]=x;checks.append({'asset_id':a['asset_id'],'pass':bool(ok),'master_metrics':mm,'runtime_metrics':met,'loop_seam':seam,'quantization_max_error':float(np.max(abs(x-m)))})
assert all(c['pass'] for c in checks),[c for c in checks if not c['pass']]
# verify exact old archive and reuse select variants, preserving IDs/path/bytes
assert sha(OLD.read_bytes())=='65c8c97e1beab8e1673178643e53e5a07fd7c0e4bee754cc14a452d8a3889c2d'
reuse=[];groups={'body_light','body_heavy','metal_light','metal_heavy','debris_tail','pin_tap','wood_cascade','kick','grounded','critical','effective','resisted','immune','punch','guard','miss','fall'}
with zipfile.ZipFile(OLD) as z:
 assert z.testzip() is None
 old=json.loads(z.read('assets/audio/_delivery/AUDIO-005/runtime_manifest.json'))
 for a in old['new_assets']+old['reused_assets']:
  if a.get('cue_label') not in groups:continue
  p=a['runtime_path'];b=z.read(p);assert sha(b)==a['runtime_sha256'];(ROOT/p).parent.mkdir(parents=True,exist_ok=True);(ROOT/p).write_bytes(b);x,sr=sf.read(ROOT/p);assert sr==SR and x.ndim==1;reuse.append(a);by.setdefault(a['cue_label'],[]).append(a);sounds[a['asset_id']]=x
manifest={'request_id':'AUDIO-006','version':'0.3','contract_version':'0.3','status':'proposed_delivered_tested_not_integrated','new_assets':assets,'reused_assets':reuse,'reuse_note':'Byte-identical runtime files from verified AUDIO-005 archive; original master path/hash/provenance retained, masters not recopied.','loop_convention':'48kHz decoded sample frames; exclusive end'}
dump(D/'runtime_manifest.json',manifest);dump(ROOT/RUN/'manifest.json',manifest);dump(ROOT/MASTER/'manifest.json',{'request_id':'AUDIO-006','version':'0.3','assets':assets})
# render illustrative event sequence at fixed proposed gains; no normalization/limiting
master=-3; seq=[];reel=np.zeros(34*SR)
def play(g,at,idx=0,gain=None,target=reel,record=True,length=None):
 a=by[g][idx%len(by[g])];x=sounds[a['asset_id']];gain=a['gain_db'] if gain is None else gain
 if length is not None:
  x=np.tile(x,math.ceil(length*SR/len(x)))[:round(length*SR)].copy();n=min(round(.04*SR),len(x)//2);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
 add(target,x*amp(master+gain),at)
 if record:seq.append({'at_s':at,'asset_id':a['asset_id'],'gain_db':gain,'duration_s':len(x)/SR})
# progressive impact episodes; physical contacts distinct and deliberately spaced
for at,body,buck,glass,detach in [(0.6,'body_light','buckle_moderate','glass_crack',None),(3.2,'body_heavy','buckle_severe','glass_shatter','detach_door'),(6.5,'body_heavy','buckle_terminal',None,'detach_wheel')]:
 play(body,at,gain=-5);play(buck,at+.025,gain=-9); 
 if glass:play(glass,at+.10,gain=-12)
 if detach:play(detach,at+.22,gain=-12)
play('mechanical_fail',8.7);play('sputter_loop',9.6,length=2.0);play('engine_cutout',11.6);play('scrape_loop',12.8,length=2.3);play('drag_loop',13.2,length=1.9);play('rattle_loop',15.5,length=1.8);play('detach_hood',17.6);play('pin_tap',19.0);play('pin_tap',19.16,1);play('wood_cascade',19.34);play('plant_step',21.1);play('weight_shift',21.45);play('high_kick',21.7);play('launch_accent',21.75);play('fall',22.45,gain=-6)
# combo physical contacts and outcome accents; no accent on guarded attempt
play('plant_step',24.0,1);play('punch',24.2,gain=-4);play('punch',24.54,1,gain=-4);play('kick',25.0,gain=-4);play('finisher_jjk',25.03);play('plant_step',26.9,2);play('punch',27.1,gain=-4);play('kick',27.56,1,gain=-4);play('finisher_jl',27.59);play('guard',29.1,gain=-4);play('resisted',30.3,gain=-4);play('immune',31.3,gain=-5);play('miss',32.3,gain=-8)
sf.write(D/'audition_reel.wav',np.column_stack([reel,reel]),SR,subtype='PCM_16');dump(D/'audition_cues.json',{'description':'Offline illustrative sequence, not gameplay capture; duplicated mono, no limiter/normalization','master_db':master,'duration_s':34,'events':seq})
# test all combinations of staged layer variants; simultaneous edge groups are gain-limited
recipes=[]
for b,bu,gl,de in [('body_light','buckle_moderate','glass_crack',None),('body_heavy','buckle_severe','glass_shatter','detach_door'),('body_heavy','buckle_terminal',None,'detach_wheel')]:
 for ids in itertools.product(*[range(len(by[g])) if g else [0] for g in (b,bu,gl,de)]):
  y=np.zeros(2*SR)
  for g,idx,at,gn in zip((b,bu,gl,de),ids,(0,.025,.10,.22),(-5,-9,-12,-12)):
   if g:play(g,at,idx,gn,target=y,record=False)
  mt=metrics(y);recipes.append({'groups':[b,bu,gl,de],'variants':ids,'metrics':mt,'pass':mt['true_peak_dbtp_est_4x']<=-1})
# staggered cascade fixture and worst simultaneous overlap, conservative reservation test
st=np.zeros(4*SR)
for j in range(8):play('pin_tap',.3+j*.135,j,gain=-11,target=st,record=False)
play('body_heavy',.65,gain=-5,target=st,record=False);play('buckle_severe',.675,gain=-9,target=st,record=False);play('glass_shatter',.75,gain=-12,target=st,record=False);play('high_kick',1.9,gain=-2,target=st,record=False);play('launch_accent',1.95,gain=-9,target=st,record=False);sf.write(D/'cascade_reference.wav',st,SR,subtype='PCM_16')
raw=np.zeros(2*SR);bounded=np.zeros_like(raw);budget=amp(-2);remaining=budget;admitted=0
for g in ['high_kick','mechanical_fail','body_heavy','buckle_terminal','glass_shatter','detach_wheel']+['pin_tap']*18:
 a=by[g][0];x=sounds[a['asset_id']]*amp(master+a['gain_db']);add(raw,x,0);p=float(np.max(abs(x)))
 if p<=remaining: add(bounded,x,0);remaining-=p;admitted+=1
val={'asset_pairs':checks,'passed_pairs':sum(c['pass'] for c in checks),'reused_count':len(reuse),'recipe_combinations':recipes,'recipe_passed':sum(c['pass'] for c in recipes),'reel':metrics(reel),'cascade':metrics(st),'overlap':{'requests':24,'admitted':admitted,'unbounded':metrics(raw),'bounded':metrics(bounded),'note':'Worst-case exact simultaneous onset; strict sum-of-peaks reservation is deliberately conservative, not a production scheduler.'},'listening':'not performed','engine_runtime':'not tested'}
assert all(c['pass'] for c in recipes) and val['reel']['true_peak_dbtp_est_4x']<=-1 and val['cascade']['true_peak_dbtp_est_4x']<=-1 and val['overlap']['bounded']['true_peak_dbtp_est_4x']<=-1
# numeric metric validation includes signal data; offline mix only
dump(D/'validation.json',val);print('new',len(assets),'loops',sum(a['loop'] for a in assets),'reuse',len(reuse),'recipes',len(recipes),'reel',val['reel'],'cascade',val['cascade'],'overlap',val['overlap']);print('loop seam max',max(c['loop_seam']['boundary_50ms_rms_delta_db'] for c in checks if c['loop_seam']))
