#!/usr/bin/env python3
"""AUDIO-007 original DSP, deterministic 48kHz PCM, no external samples.
Usage: python generate_audio.py OUTPUT_ROOT VERIFIED_AUDIO006_ZIP
"""
import sys, json, hashlib, zipfile, itertools, math, shutil, subprocess
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
SR=48000; MASTER=-3.; BASE='assets/audio'; D=f'{BASE}/_delivery/AUDIO-007'
PREV='82fbec886f92d630e8a8b1ee3b283bb02d38d26b7ec3e8026a003e9d4d8ebb9b'
ROOT=Path(sys.argv[1]); OLD=Path(sys.argv[2]); OUT=ROOT/D; OUT.mkdir(parents=True,exist_ok=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def put(p,x):
 p=ROOT/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(x)
def dump(name,obj): (OUT/name).write_text(json.dumps(obj,indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
def db(a):return 20*np.log10(max(float(a),1e-12))
def g(d):return 10**(d/20)
def nrm(x):return x/max(np.max(np.abs(x)),1e-10)
def band(r,n,lo,hi):
 return nrm(signal.sosfilt(signal.butter(3,[lo,hi],fs=SR,btype='bandpass',output='sos'),r.normal(size=n)))
def env(t,a,d):return (1-np.exp(-t/max(a,1e-5)))*np.exp(-t/d)
def chirp(t,f0,f1,decay,attack=.001):
 # Frequency evolves exponentially with decay, not a fixed oscillator beep.
 k=max(decay,.001); phase=2*np.pi*(f1*t+(f0-f1)*k*(1-np.exp(-t/k)))
 return np.sin(phase)*env(t,attack,k*1.6)
def resonances(r,t,fs,decays):
 return sum((.7+0.3*r.random())*np.sin(2*np.pi*f*t+r.uniform(-.3,.3))*env(t,.0008,d) for f,d in zip(fs,decays))/len(fs)
def add(x,y,ms):
 k=round(ms*SR/1000); n=min(len(y),len(x)-k)
 if n>0:x[k:k+n]+=y[:n]
def grains(r,n,count,lo,hi,dec,span=.7):
 x=np.zeros(n)
 for j in range(count):
  k=int((j/max(1,count-1)*span+.012*r.random())*n); nn=min(n-k,int(SR*dec*5));
  if nn<=1:continue
  t=np.arange(nn)/SR; y=band(r,nn,lo,hi)*env(t,.0006,dec)*(1-j/(count+2))*(.5+r.random()*.5); x[k:k+nn]+=y
 return nrm(x)
def impact(r,t,w=1,hard=1):
 n=len(t); s=r.uniform(.90,1.1); body=(.95*chirp(t,210*s,76*s,.065*w)+.34*chirp(t,480*s,190*s,.035*w)+.52*band(r,n,90,750)*env(t,.0018,.075*w));
 slap=(.95*band(r,n,750,4600)*env(t,.00045,.014*hard)+.27*band(r,n,4200,9500)*env(t,.00025,.006));
 mid=.35*band(r,n,240,1800)*env(t,.002,.10*w)
 return np.tanh(1.45*(body+slap+mid))
def sparkle(r,t,kind):
 n=len(t); x=np.zeros(n); s=r.uniform(.94,1.06)
 if kind=='parry':
  x=.8*band(r,n,1100,7000)*env(t,.0005,.012)+.72*resonances(r,t,np.array([610,1240,1865,2860])*s,[.13,.10,.07,.04]);
  add(x, .75*resonances(r,t,np.array([920,1820,2750])*s,[.085,.065,.04])+.3*band(r,n,1800,7000)*env(t,.001,.019),44)
 elif kind=='critical':
  x=.75*band(r,n,1600,8200)*env(t,.0005,.022)+.62*chirp(t,1850*s,550*s,.045)+.45*grains(r,n,6,2200,9000,.012,.55)+.42*resonances(r,t,np.array([750,1220,2470])*s,[.11,.07,.06])
 elif kind=='effective':
  x=.50*band(r,n,900,4200)*env(t,.001,.027)+.75*chirp(t,540*s,1250*s,.065)+.4*resonances(r,t,np.array([440,890,1360])*s,[.11,.09,.05])
 elif kind=='charge_ready':
  x=.55*resonances(r,t,np.array([540,1100,1930])*s,[.11,.085,.05])+.42*band(r,n,1000,5500)*env(t,.002,.021);add(x,.55*chirp(t,850*s,1520*s,.045),60)
 elif kind=='boss_warning_a':
  x=.7*chirp(t,360*s,180*s,.12)+.5*band(r,n,250,1800)*env(t,.008,.11); add(x,.95*chirp(t,390*s,195*s,.10)+.42*band(r,n,300,1600)*env(t,.008,.09),170)
 elif kind=='boss_warning_b':
  x=.63*chirp(t,650*s,240*s,.065)+.32*band(r,n,900,3200)*env(t,.003,.055); add(x,.7*chirp(t,780*s,350*s,.06),110);add(x,.7*chirp(t,920*s,410*s,.08)+.30*band(r,n,1200,4200)*env(t,.003,.055),220)
 elif kind=='area_warning':
  x=.60*chirp(t,380*s,710*s,.14)+.38*band(r,n,600,4200)*env(t,.012,.11);add(x,.65*chirp(t,760*s,510*s,.06),160)
 return x
# label, variants, duration s, raw peak dBFS, initial cue gain dB, bus, priority, loop
SPECS=[
 ('fight_light',3,.28,-4,-1,'combat',95,False),('fight_heavy',3,.39,-2.8,-1,'combat',98,False),
 ('kick_power',3,.40,-2.8,-1,'combat',98,False),('guard_clack',3,.24,-5,-3,'combat',96,False),
 ('critical_flash',3,.29,-5,-8,'combat',96,False),('effective_flash',2,.28,-6,-9,'combat',94,False),
 ('parry_confirm',3,.34,-3,-1,'combat',100,False),('charge_ready',2,.26,-6,-6,'combat',80,False),
 ('charge_loop',2,2.4,-9,-12,'combat',75,True),('charge_release',3,.42,-5,-5,'combat',88,False),
 ('spin_sweep',2,.33,-6,-7,'combat',80,False),('launch_rise',2,.36,-5,-7,'combat',85,False),
 ('land_heavy',3,.46,-3,-3,'combat',91,False),('throw_release',2,.36,-4,-4,'combat',92,False),
 ('boss_warning_a',2,.52,-6,-4,'combat',99,False),('boss_warning_b',2,.52,-6,-4,'combat',99,False),
 ('area_warning',2,.48,-6,-5,'combat',99,False),('area_pulse',2,.47,-4,-5,'combat',91,False),
 ('wall_hit',2,.28,-5,-5,'foley',78,False),('floor_hit',2,.32,-5,-5,'foley',78,False),
 ('wall_fracture',3,.52,-3,-4,'foley',90,False),('floor_crater',3,.57,-3,-4,'foley',91,False),
 ('vehicle_slam',3,.62,-3,-3,'vehicles',92,False),('crumple_deep',2,.64,-4,-8,'vehicles',85,False),
 ('boost_loop',2,2.4,-9,-11,'vehicles',70,True),('wheel_scrape',2,2.4,-9,-12,'vehicles',60,True),
 ('boost_start',2,.39,-5,-6,'vehicles',76,False)]
def periodic(r,t,kind):
 n=len(t); dur=n/SR; freq=np.fft.rfftfreq(n,1/SR); Z=np.fft.rfft(r.normal(size=n));
 def pnoise(lo,hi):
  weight=(1-np.exp(-(freq/max(lo,1))**4))*np.exp(-(freq/hi)**4);return nrm(np.fft.irfft(Z*weight,n))
 phase=2*np.pi*t/dur
 def tone(f,k=1):return np.sin(2*np.pi*round(f*dur)/dur*t+k*np.sin(phase*2))
 if kind=='charge_loop':return (.43*tone(136)+.24*tone(273)+.15*tone(411)+.40*pnoise(320,2100))*(.82+.18*np.cos(phase*3))
 if kind=='boost_loop':return (.35*tone(95,2)+.28*tone(190,1)+.14*tone(285)+.60*pnoise(180,3000))*(.87+.13*np.sin(phase*5))
 return (.55*pnoise(280,4100)+.26*tone(510)+.22*tone(713)+.24*pnoise(90,680))*(.82+.18*np.cos(phase*9))
def synth(r,t,kind):
 n=len(t)
 if kind in ['fight_light','fight_heavy','kick_power']:
  w={'fight_light':.58,'fight_heavy':1.18,'kick_power':1.1}[kind];x=impact(r,t,w,1.15 if kind=='kick_power' else 1.)
  if kind=='kick_power':add(x,.42*chirp(t,360,106,.050)+.28*band(r,n,900,4100)*env(t,.001,.025),13)
  return x
 if kind=='guard_clack':return .84*band(r,n,850,6200)*env(t,.0005,.015)+.55*resonances(r,t,[480,980,1760,3030],[.08,.045,.035,.024])+.28*chirp(t,230,112,.035)
 mapping={'critical_flash':'critical','effective_flash':'effective','parry_confirm':'parry','charge_ready':'charge_ready','boss_warning_a':'boss_warning_a','boss_warning_b':'boss_warning_b','area_warning':'area_warning'}
 if kind in mapping:return sparkle(r,t,mapping[kind])
 if kind in ['charge_release','spin_sweep','launch_rise','boost_start']:
  f0,f1,dec={'charge_release':(320,1250,.09),'spin_sweep':(940,360,.055),'launch_rise':(310,1100,.085),'boost_start':(125,420,.12)}[kind];x=.65*chirp(t,f0*r.uniform(.9,1.1),f1,.1)+.75*band(r,n,220,4800)*env(t,.008,dec)
  if kind=='charge_release':add(x,.45*band(r,n,1200,6200)*env(t,.001,.022),23)
  return x
 if kind=='throw_release':return .85*band(r,n,300,3800)*env(t,.010,.065)+.55*chirp(t,240,100,.060)+.22*grains(r,n,3,600,2500,.015,.4)
 if kind=='land_heavy':
  x=.86*impact(r,t,1.4,.7)+.32*band(r,n,90,680)*env(t,.003,.14);add(x,.38*band(r,n,120,2300)*env(t,.002,.034),62);return x
 if kind=='area_pulse':return .86*chirp(t,165,62,.10)+.50*band(r,n,140,1400)*env(t,.003,.14)+.48*band(r,n,1000,6500)*env(t,.001,.038)
 if kind=='wall_hit':return .80*impact(r,t,.62,1.5)+.46*resonances(r,t,[430,870,1440,2560],[.065,.045,.04,.025])
 if kind=='floor_hit':return .92*chirp(t,175,69,.065)+.70*band(r,n,140,2000)*env(t,.001,.068)+.32*band(r,n,1400,5800)*env(t,.0007,.017)
 if kind=='wall_fracture':return .68*impact(r,t,.9,1.3)+.53*grains(r,n,13,420,6500,.014,.78)+.34*band(r,n,170,1200)*env(t,.002,.14)
 if kind=='floor_crater':return .88*chirp(t,145,51,.12)+.70*band(r,n,100,1900)*env(t,.001,.15)+.50*grains(r,n,18,400,5400,.019,.80)
 if kind=='vehicle_slam':return .92*impact(r,t,1.65,1.2)+.44*resonances(r,t,[220,380,760,1330,2090],[.17,.13,.09,.07,.05])+.42*grains(r,n,6,900,4800,.028,.6)
 if kind=='crumple_deep':return .65*band(r,n,120,3000)*env(t,.001,.22)+.55*grains(r,n,9,300,5400,.034,.8)+.50*resonances(r,t,[180,315,713,1070],[.18,.13,.085,.06])
 raise ValueError(kind)
def metrics(y):
 y=np.asarray(y); rms=np.sqrt(np.mean(y*y)); peak=float(np.max(np.abs(y))); true=float(np.max(np.abs(signal.resample_poly(y,4,1)))); w=2400; power=np.convolve(y*y,np.ones(w)/w,'valid') if len(y)>=w else np.array([rms*rms]); spec=np.abs(np.fft.rfft(y)); freq=np.fft.rfftfreq(len(y),1/SR)
 return dict(peak_dbfs=round(db(peak),3),estimated_true_peak_dbtp=round(db(true),3),rms_dbfs=round(db(rms),3),max_50ms_rms_dbfs=round(db(np.sqrt(power.max())),3),spectral_centroid_hz=round(float(np.sum(spec*freq)/max(spec.sum(),1e-10)),1),dc_abs=float(abs(y.mean())),clipped_samples=int(np.sum(np.abs(y)>=1)),finite=bool(np.isfinite(y).all()))
assets=[]; tests=[]; groups={}; data={}; variants={}; R=0
for label,num,duration,peak,gain,bus,priority,loop in SPECS:
 for v in range(1,num+1):
  R+=1; seed=707000+R;r=np.random.default_rng(seed); t=np.arange(round(duration*SR))/SR
  x=periodic(r,t,label) if loop else synth(r,t,label); x-=np.mean(x)
  if loop:
   # Select a periodic boundary near smooth zero and matched 50ms energy.
   # Rolling does not alter periodicity. Compare 256 candidate positions.
   w=2400; candidates=[]
   for k in np.linspace(0,len(x)-1,256,dtype=int):
    y=np.roll(x,-k); a=np.sqrt(np.mean(y[:w]**2)); b=np.sqrt(np.mean(y[-w:]**2));
    candidates.append((abs(db(a)-db(b))+.8*abs(y[0]-y[-1]),k))
   x=np.roll(x,-min(candidates)[1])
  else:
   w=int(.018*SR); x[:48]*=np.linspace(0,1,48); x[-w:]*=np.linspace(1,0,w)
  x=nrm(x)*g(peak); stem=f'{label}_{v:02d}.wav'; source=f'{BASE}/kinetic/AUDIO-007/v0.3/{label}/{stem}'; runtime=f'{BASE}/runtime/AUDIO-007/v0.3/{label}/{stem}'
  for p,fmt in [(source,'PCM_24'),(runtime,'PCM_16')]:
   f=ROOT/p;f.parent.mkdir(parents=True,exist_ok=True);sf.write(f,x,SR,subtype=fmt)
  y,sr=sf.read(ROOT/runtime); m,sr2=sf.read(ROOT/source); met=metrics(y); info=sf.info(ROOT/runtime); mi=sf.info(ROOT/source); seam=None
  checks={'format':info.subtype=='PCM_16' and mi.subtype=='PCM_24' and sr==sr2==SR and info.channels==mi.channels==1,'frames':len(y)==len(m)==len(t),'peak':met['estimated_true_peak_dbtp']<=-1 and met['clipped_samples']==0,'finite_dc':met['finite'] and met['dc_abs']<.002,'quantization':float(np.max(abs(y-m)))<3.2e-5}
  if loop:
   step=float(abs(y[0]-y[-1])); ratio=step/max(float(np.percentile(abs(np.diff(y)),99)),1e-9); delta=abs(db(np.sqrt(np.mean(y[:2400]**2)))-db(np.sqrt(np.mean(y[-2400:]**2)))); seam={'step_ratio_p99':ratio,'rms_delta_db':delta};checks['loop']=ratio<=1.5 and delta<=1.0
  else:checks['endpoints']=abs(y[0])<=1/32768 and abs(y[-1])<=1/32768
  aid=f'AUDIO-007.{label}.{v:02d}';row=dict(request_id='AUDIO-007',asset_id=aid,version='0.3',cue_label=label,event_id=None,status='delivered_objective_test_only',source_path=source,source_sha256=sha((ROOT/source).read_bytes()),runtime_path=runtime,runtime_sha256=sha((ROOT/runtime).read_bytes()),master_format='PCM_24 WAV',runtime_format='PCM_16 WAV',sample_rate_hz=SR,channels=1,frames=len(y),duration_s=duration,loop=loop,loop_start_sample=0 if loop else None,loop_end_sample_exclusive=len(y) if loop else None,bus=bus,spatial_mode='mono_3d',gain_db=gain,min_distance_m=2,max_distance_m=42 if 'boss_warning' in label else (36 if bus=='vehicles' else 25),randomization_group=label,priority=priority,group_voice_cap=1 if loop or 'warning' in label else 2,seed=seed,provenance='Original deterministic numerical DSP; no third-party recordings, samples, music or voices.',license=f'{D}/LICENSE.md',compatibility='v0.3 additive local cue; lead approval and runtime verification pending',metrics=met)
  assets.append(row);tests.append({'asset_id':aid,'checks':checks,'loop_metrics':seam,'metrics':met,'pass':all(checks.values())});groups.setdefault(label,[]).append(row);data[aid]=y
old_bytes=OLD.read_bytes();assert sha(old_bytes)==PREV;z=zipfile.ZipFile(OLD);assert z.testzip() is None
old_dir='assets/audio/_delivery/AUDIO-006';old_sums=z.read(old_dir+'/SHA256SUMS.txt').decode().splitlines();assert all(sha(z.read(line.split('  ',1)[1]))==line.split('  ',1)[0] for line in old_sums if line.strip());old=json.loads(z.read(old_dir+'/runtime_manifest.json'))
# Retain exact prior IDs and paths. Choose representative variants for older mechanics, all fracture variants for variation.
reuse_labels={'punch':1,'guard':1,'miss':2,'resisted':3,'immune':2,'effective':1,'grounded':2,'fall':2,'pin_tap':3,'wood_cascade':2,'body_light':2,'body_heavy':2,'metal_light':2,'metal_heavy':2,'debris_tail':2,'glass_crack':2,'glass_shatter':2,'buckle_moderate':2,'buckle_severe':2,'buckle_terminal':2,'detach_door':2,'detach_hood':2,'detach_wheel':2,'mechanical_fail':2,'engine_cutout':2,'scrape_loop':1,'drag_loop':1,'rattle_loop':1,'sputter_loop':1,'plant_step':2,'weight_shift':2,'finisher_jjk':2,'finisher_jl':2,'high_kick':1,'launch_accent':1}
reused=[];counts={}
for a in old['new_assets']+old['reused_assets']:
 l=a['cue_label']; c=counts.get(l,0)
 if c>=reuse_labels.get(l,0):continue
 counts[l]=c+1; p=a['runtime_path']; b=z.read(p);assert sha(b)==a['runtime_sha256'];put(p,b);a=dict(a);a['reuse_from_archive_sha256']=PREV;reused.append(a);groups.setdefault(l,[]).append(a);data[a['asset_id']]=sf.read(ROOT/p)[0]
assert counts==reuse_labels,(counts,reuse_labels)
assert len({a['asset_id'] for a in assets+reused})==len(assets+reused)
assert len({a['runtime_sha256'] for a in assets+reused})==len(assets+reused)
assert all(t['pass'] for t in tests),[t for t in tests if not t['pass']]
manifest=dict(request_id='AUDIO-007',version='0.3',contract_version='0.3',status='delivered_tested_not_integrated',new_assets=assets,reused_assets=reused,previous_archive_sha256=PREV,loop_convention='48kHz sample frames, exclusive end; no new shared event IDs',reuse_note='Reused runtime bytes copied exactly; prior masters remain in previous deliveries.')
dump('runtime_manifest.json',manifest);dump('master_manifest.json',{'request_id':'AUDIO-007','version':'0.3','assets':[{k:a[k] for k in ('asset_id','source_path','source_sha256','duration_s','frames','sample_rate_hz','channels','master_format','provenance','license','loop','loop_start_sample','loop_end_sample_exclusive')} for a in assets]})
# Offline calibrated compositions, all dB gains include master once. No individual loudness normalization.
def render(layers, duration=1.2):
 y=np.zeros(round(duration*SR))
 for cue,idx,delay,level in layers:
  row=groups[cue][idx]; x=data[row['asset_id']]*g(MASTER+level);add(y,x,delay)
 return y
def mm(y):return {'peak_dbfs':round(db(np.max(abs(y))),3),'estimated_true_peak_dbtp':round(db(np.max(abs(signal.resample_poly(y,4,1)))),3),'rms_dbfs':round(db(np.sqrt(np.mean(y*y))),3),'clipped_samples':int(np.sum(abs(y)>=1))}
# 9+9 etc, per recipe all independent variants. Primary + outcome accent, actual launch separate.
recipes={
 'critical_heavy':[('fight_heavy',0,-1),('critical_flash',10,-10)],
 'effective_light':[('fight_light',0,-1),('effective_flash',12,-10)],
 'power_launch':[('kick_power',0,-1),('launch_rise',45,-10)],
 'charge_hit':[('charge_release',0,-7),('fight_heavy',45,-1)],
 'area_contact':[('area_pulse',0,-7),('fight_heavy',30,-4)],
 'vehicle_crumple':[('vehicle_slam',0,-3),('crumple_deep',10,-10),('debris_tail',85,-13)],
 'floor_break':[('floor_crater',0,-4),('debris_tail',85,-13)],
 'wall_break':[('wall_fracture',0,-4),('debris_tail',85,-13)]}
recipe_tests=[]
for name,ls in recipes.items():
 for idx in itertools.product(*(range(len(groups[l[0]])) for l in ls)):
  layers=[(cue,i,d,lev) for (cue,d,lev),i in zip(ls,idx)];y=render(layers);met=mm(y);recipe_tests.append({'recipe':name,'variants':list(idx),'metrics':met,'pass':met['estimated_true_peak_dbtp']<=-1 and met['clipped_samples']==0})
assert all(a['pass'] for a in recipe_tests),[a for a in recipe_tests if not a['pass']]
dump('recipes.json',{'master_db':MASTER,'layers_format':['cue_label','delay_ms','cue_gain_db'],'recipes':recipes,'note':'Layer on actual resolved events; no extra fabricated collision timing. Delays represent internal sound onset, not gameplay timing.'})
# same gain previous guard vs parry; equal-peak comparison retains waveform shape, no normalizing main reel.
segments=[]; Y=np.zeros(SR*42)
def place(sec,name,layers):
 x=render(layers,1.5);add(Y,x,sec*1000);segments.append({'start_s':sec,'description':name,'layers':layers,'metrics':mm(x)})
place(.5,'Previous AUDIO004 punch (same gain as new)',[('punch',0,0,-1)])
place(2,'New light impact',[('fight_light',0,0,-1)])
place(3.5,'New heavy impact',[('fight_heavy',1,0,-1)])
place(5,'Old ordinary guard at same gain',[('guard',0,0,-1)])
place(6.5,'New ordinary guard',[('guard_clack',0,0,-3)])
place(8,'Successful parry unique confirmation',[('parry_confirm',0,0,-1)])
place(9.5,'Confirmed critical heavy',[('fight_heavy',0,0,-1),('critical_flash',0,10,-10)])
place(11,'Resisted contact',[('resisted',0,0,-4)])
place(12.5,'Immunity',[('immune',0,0,-6)])
# charge sequence actual state loop fades; release and confirmed contact separate
loop= data[groups['charge_loop'][0]['asset_id']][:int(1.35*SR)].copy()*g(MASTER-12);loop[:2400]*=np.linspace(0,1,2400);loop[-2400:]*=np.linspace(1,0,2400);add(Y,loop,14000);segments.append({'start_s':14,'description':'Charge state loop','duration_s':1.35,'metrics':mm(loop)})
place(15,'Charge ready',[('charge_ready',0,0,-6)])
place(16,'Charge release + heavy contact',[('charge_release',1,0,-7),('fight_heavy',2,45,-1)])
place(17.5,'Spin / contact',[('spin_sweep',0,0,-7),('fight_light',1,95,-1)])
place(19,'High kick + actual launch',[('kick_power',0,0,-1),('launch_rise',1,45,-10)])
place(20.4,'Actual landing',[('land_heavy',0,0,-3)])
place(22,'Throw release and separate land',[('throw_release',0,0,-4),('land_heavy',1,540,-3)])
place(24,'Boss warning A',[('boss_warning_a',0,0,-4)])
place(25.2,'Boss warning B',[('boss_warning_b',0,0,-4)])
place(26.4,'Area warning',[('area_warning',0,0,-5)])
place(27.4,'Area pulse and bounded contact',[('area_pulse',0,0,-7),('fight_heavy',0,30,-4),('fight_light',2,150,-12)])
place(29,'Wall fracture and tail',[('wall_fracture',0,0,-4),('debris_tail',0,85,-13)])
place(30.5,'Floor crater and tail',[('floor_crater',0,0,-4),('debris_tail',1,85,-13)])
place(32,'Vehicle slam and crumple',[('vehicle_slam',0,0,-3),('crumple_deep',1,10,-10),('debris_tail',0,85,-13)])
place(33.5,'Boost onset',[('boost_start',0,0,-6)])
for start,lbl,dur,lev in [(33.8,'boost_loop',1.5,-11),(36,'wheel_scrape',2.3,-12)]:
 x=data[groups[lbl][0]['asset_id']][:int(dur*SR)].copy()*g(MASTER+lev);x[:2400]*=np.linspace(0,1,2400);x[-2400:]*=np.linspace(1,0,2400);add(Y,x,1000*start);segments.append({'start_s':start,'description':lbl,'duration_s':dur,'metrics':mm(x)})
place(38.7,'Solid wall impact without fracture',[('wall_hit',0,0,-5)])
place(40.2,'Solid floor impact without crater',[('floor_hit',0,0,-5)])
place(35.3,'Mechanical failure and cutout',[('mechanical_fail',0,0,-9),('engine_cutout',0,55,-6)])
assert mm(Y)['estimated_true_peak_dbtp']<=-1
sf.write(OUT/'audition_reel.wav',np.column_stack([Y,Y]),SR,subtype='PCM_16');dump('audition_cues.json',sorted(segments,key=lambda x:x['start_s']))
# Equal-peak A/B: previous and new contact at -9 dBFS, guard and parry same peak; label clearly.
AB=np.zeros(SR*8)
for i,lbl in enumerate(['punch','fight_heavy','guard','parry_confirm']):
 x=data[groups[lbl][0]['asset_id']];x=x/max(abs(x))*g(-9);add(AB,x,500+i*1800)
sf.write(OUT/'equal_peak_ab.wav',np.column_stack([AB,AB]),SR,subtype='PCM_16')
# Simultaneous worst-case: reserve primary parry and attack; aggregate secondary contacts in actual same instant.
# Conservative sum of peaks for each priority tier. Scale secondaries smoothly as whole group, not limiter claim.
requests=[('parry_confirm',0,-1,100),('fight_heavy',0,-1,98),('vehicle_slam',0,-3,92),('wall_fracture',0,-4,90),('floor_crater',0,-4,91),('area_pulse',0,-5,91)]+[('fight_light',i%3,-1,60) for i in range(10)]+[('debris_tail',i%2,-10,40) for i in range(12)]
raw=np.zeros(SR*2)
for cue,idx,level,priority in requests:add(raw,data[groups[cue][idx]['asset_id']]*g(MASTER+level),0)
# Real candidate scheduler still lead owned. Offline fixture 2 reserves + 5 secondaries, power headroom managed by tier trim.
selected=sorted(enumerate(requests),key=lambda x:(-x[1][3],x[0]))[:7]; main=np.zeros(SR*2); sec=np.zeros_like(main); entries=[]
for i,(j,(cue,idx,level,pri)) in enumerate(selected):
 x=data[groups[cue][idx]['asset_id']]*g(MASTER+level); add(main if i<2 else sec,x,0);entries.append({'cue':cue,'priority':pri,'tier':'reserved' if i<2 else 'secondary'})
# main and secondary tier peak upper-bound; reserve primary contrast, no hard clip. 
ceiling=g(-2); mp=np.max(abs(signal.resample_poly(main,4,1))); sp=np.max(abs(signal.resample_poly(sec,4,1))); mg=min(1,ceiling*.79/max(mp,1e-10)); sg=min(1,max(0,ceiling-mg*mp)/max(sp,1e-10)); safe=main*mg+sec*sg; assert mm(safe)['estimated_true_peak_dbtp']<=-1
sf.write(OUT/'overlap_reference.wav',safe,SR,subtype='PCM_16')
validation={'asset_count':len(assets),'asset_pass':sum(t['pass'] for t in tests),'reused_count':len(reused),'previous_archive_sha256':PREV,'previous_archive_listed_hashes_verified':len(old_sums),'assets':tests,'recipe_count':len(recipe_tests),'recipe_pass':sum(t['pass'] for t in recipe_tests),'recipes':recipe_tests,'audition':mm(Y),'equal_peak_ab':mm(AB),'overlap':{'requests':len(requests),'admitted':len(selected),'dropped':len(requests)-len(selected),'primary_trim_db':db(mg),'secondary_trim_db':db(sg),'raw':mm(raw),'bounded':mm(safe),'selected':entries,'limit':'offline simultaneous stress, not runtime throughput; group scaling may mask quiet details; tune against actual scene'},'limitations':'4x estimated true peak, offline numerical validation; no physical listening, Godot output, real scheduler or creative acceptance.'}
dump('validation.json',validation)
print(json.dumps({k:v for k,v in validation.items() if k not in ('assets','recipes')},indent=2));print('new groups',len(SPECS),'loops',sum(a['loop'] for a in assets))
