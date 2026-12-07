#!/usr/bin/env python3
"""AUDIO-008 original deterministic DSP, additive bank, offline reference renderer.
Run: python generate_audio.py --prior AUDIO007.zip --out staging_directory
Requires numpy scipy soundfile; ffmpeg optional for separate loudness measurement.
"""
import argparse, hashlib, json, math, pathlib, zipfile, itertools
from collections import Counter
import numpy as np
import scipy.signal as sig
import soundfile as sf
SR=48000
PRIOR='bbbf993eca2bd07065a97f492af30445b91ac8d74664e4de50580ab52d289bf8'
D='assets/audio/_delivery/AUDIO-008'
# group, variants, duration seconds, nominal peak dBFS, event gain dB, bus, priority, loop
SPEC=[
 ('clean_punch',3,.23,-4,-1,'combat',100,False),('heavy_contact',3,.34,-3,-1,'combat',100,False),
 ('guard_deflect',2,.22,-5,-3,'combat',96,False),('critical_accent',2,.26,-5,-9,'combat',93,False),
 ('parry_reward',2,.32,-4,-1,'combat',110,False),('attack_whiff',2,.19,-8,-8,'combat',72,False),
 ('snap_kick',3,.30,-3,-1,'combat',100,False),('air_punch',2,.24,-4,-1,'combat',100,False),
 ('air_kick',2,.31,-3,-1,'combat',100,False),('flying_knee',2,.32,-3,-1,'combat',100,False),
 ('spin_motion',2,.32,-7,-9,'foley',72,False),('spin_contact',3,.29,-3,-1,'combat',100,False),
 ('push_contact',2,.28,-5,-3,'combat',90,False),('swing_hold',2,2.0,-8,-14,'foley',55,True),
 ('swing_release',2,.27,-5,-5,'combat',90,False),('heavy_land',3,.48,-3,-2,'combat',99,False),
 ('area_release',2,.37,-5,-8,'combat',85,False),('sheet_crush',3,.25,-8,-8,'foley',46,False),
 ('sheet_scuff',2,.17,-11,-11,'foley',38,False),('glass_craze',2,.28,-6,-7,'foley',78,False),
 ('glass_break',3,.59,-5,-6,'foley',88,False),('metal_panel',3,.49,-4,-7,'vehicles',86,False),
 ('masonry_hit',2,.26,-5,-5,'foley',84,False),('masonry_fracture',3,.65,-4,-5,'foley',91,False),
 ('concrete_slam',3,.40,-3,-3,'foley',94,False),('concrete_dent',2,.61,-4,-7,'foley',88,False),
 ('chassis_light',2,.28,-6,-5,'vehicles',90,False),('chassis_heavy',3,.59,-3,-2,'vehicles',102,False),
 ('engine_detach',2,.65,-4,-6,'vehicles',92,False),('engine_fail',2,.78,-4,-5,'vehicles',105,False)]

def digest(b):return hashlib.sha256(b).hexdigest()
def db(a):return float(20*np.log10(max(float(a),1e-12)))
def lin(a):return 10**(a/20)
def peak(x):return float(np.max(np.abs(x)))
def rms(x):return float(np.sqrt(np.mean(x*x)))
def noise(r,n,lo,hi):
    x=r.standard_normal(n); y=sig.sosfilt(sig.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x)
    return y/max(rms(y),1e-9)
def env(t,a,d):return (1-np.exp(-np.maximum(t,0)/a))*np.exp(-np.maximum(t,0)/d)*(t>=0)
def mode(t,f,d,a=.001):return np.sin(2*np.pi*f*t)*env(t,a,d)
def shifted(x,k):
    y=np.zeros_like(x)
    if k<len(x):y[k:]=x[:len(x)-k]
    return y

def synth(group,duration,seed,peak_db,loop):
    r=np.random.default_rng(seed);n=round(duration*SR);t=np.arange(n)/SR;v=r.uniform(.92,1.08)
    # Independent physical body, transient, resonances and granular secondary layers.
    def body(f=110,d=.07):
        return (.8*mode(t,f*v,d)+.37*mode(t,2.18*f*v,d*.65)+.28*noise(r,n,90,850)*env(t,.0014,d*.72))
    def snap(f=1900,d=.022):return .50*noise(r,n,f*.55,min(f*2.5,18000))*env(t,.00045,d)
    def ring(freqs,d=.10):return sum(mode(t,f*v,d*(1-i*.08),.0006)/(1+i*.65) for i,f in enumerate(freqs))
    def grains(lo,hi,count,span,decay=.025):
        y=np.zeros(n);a=noise(r,n,lo,hi)
        for j,k in enumerate(sorted(r.uniform(.003,span,count))):
            y+=shifted(a*env(t,.0005,decay*r.uniform(.65,1.3)),int(k*SR))*r.uniform(.3,.85)*np.exp(-j/max(count*.8,1))
        return y
    def sweep(f0,f1,d=.09):
        phase=2*np.pi*(f0*t+(f1-f0)*t*t/(2*duration));return np.sin(phase)*env(t,.008,d)
    if group=='clean_punch':x=body(145,.062)+snap(2200,.018)+.20*ring([480,970],.028)
    elif group=='heavy_contact':x=body(93,.104)+.72*snap(1800,.023)+.35*ring([290,570,1060],.055)+.18*shifted(body(125,.045),int(.024*SR))
    elif group=='guard_deflect':x=.44*body(190,.032)+snap(3600,.016)+.50*ring([710,1280,2390],.055)
    elif group=='critical_accent':x=.43*ring([870,1450,2780],.055)+.48*sweep(2400,680,.047)+.34*grains(2600,9600,6,.1,.008)
    elif group=='parry_reward':x=.78*ring([620,1360,2390],.080)+.55*snap(3600,.014)+.35*shifted(ring([1030,1860,3060],.063),int(.048*SR))+.26*body(195,.04)
    elif group in ('attack_whiff','spin_motion','swing_release','area_release'):
        x=noise(r,n,500,6500)*env(t,.021 if group=='spin_motion' else .009,.055 if group=='attack_whiff' else .095)
        if group!='attack_whiff':x+=.40*sweep(180,900 if group=='area_release' else 440,.09)
        if group=='spin_motion':x*=.70+.3*np.sin(2*np.pi*7*t)
    elif group in ('snap_kick','air_kick','flying_knee','air_punch','spin_contact','push_contact'):
        f,dec,bright={'snap_kick':(122,.080,4100),'air_kick':(95,.095,2900),'flying_knee':(86,.105,1700),'air_punch':(148,.070,2300),'spin_contact':(111,.082,2800),'push_contact':(98,.075,950)}[group]
        x=body(f,dec)+snap(bright,.019)*(.40 if group=='push_contact' else 1.0)+.20*ring([370,840],.041)
        if group=='snap_kick':x+=.33*shifted(snap(5600,.010),int(.007*SR))
    elif group=='swing_hold':
        # Circular filtered noise in frequency domain + integer-cycle AM; inherently periodic.
        f=np.fft.rfftfreq(n,1/SR); q=np.fft.rfft(r.standard_normal(n));q*=np.exp(-.5*((f-1100)/720)**2)*(1-np.exp(-(f/220)**2));x=np.fft.irfft(q,n)
        x*=.68+.27*np.cos(2*np.pi*4*t/duration)+.05*np.cos(2*np.pi*8*t/duration)
        # Rotate at a locally quiet seam, smooth periodic crossfade is unnecessary.
        candidates=np.argsort(np.abs(x)+np.abs(np.roll(x,1)))[:400]; k=min(candidates,key=lambda k:abs(db(rms(np.roll(x,-int(k))[:4800]))-db(rms(np.roll(x,-int(k))[-4800:]))));x=np.roll(x,-int(k))
    elif group=='heavy_land':x=body(68,.14)+.45*snap(1300,.04)+.32*shifted(body(100,.06),int(.055*SR))+.22*grains(320,4200,5,.22,.023)
    elif group=='sheet_crush':x=.65*grains(420,5900,12,.17,.011)+.28*noise(r,n,300,1700)*env(t,.006,.10)+.10*body(225,.024)
    elif group=='sheet_scuff':x=noise(r,n,650,4100)*env(t,.012,.038)*(.75+.25*np.sin(2*np.pi*23*t))
    elif group=='glass_craze':x=.66*grains(2100,13000,7,.12,.008)+.32*ring([2300,4160,6340],.045)
    elif group=='glass_break':x=.6*snap(5800,.014)+.72*grains(1600,14000,24,.40,.014)+.28*ring([1810,3140,5910],.08)
    elif group=='metal_panel':x=.38*body(130,.09)+.64*grains(450,6800,9,.22,.032)+.45*ring([310,590,1080,1950],.12)+.22*sweep(580,210,.12)
    elif group=='masonry_hit':x=.7*body(120,.06)+.47*grains(600,5200,4,.06,.021)+.37*snap(2200,.017)
    elif group=='masonry_fracture':x=body(84,.12)+.65*grains(280,5900,18,.42,.033)+.34*snap(3300,.024)
    elif group=='concrete_slam':x=body(73,.11)+.38*ring([180,360,740],.08)+.65*snap(2100,.03)+.22*grains(500,5300,6,.18,.022)
    elif group=='concrete_dent':x=.57*body(67,.13)+.72*grains(210,4800,19,.38,.034)+.29*snap(2000,.025)
    elif group=='chassis_light':x=.65*body(135,.065)+.40*ring([390,870,1650],.075)+.32*snap(1700,.025)
    elif group=='chassis_heavy':x=body(64,.15)+.40*body(140,.08)+.55*grains(280,5200,10,.27,.046)+.32*ring([205,475,940],.13)+.40*snap(1900,.022)
    elif group=='engine_detach':x=body(72,.11)+.62*shifted(body(95,.09),int(.075*SR))+.66*ring([245,590,1410],.14)+.50*grains(350,5800,10,.44,.028)
    elif group=='engine_fail':x=.66*grains(100,2300,8,.32,.045)+.45*sweep(125,32,.18)+.30*ring([240,520,940],.09)+.55*shifted(body(65,.07),int(.32*SR))
    else:raise ValueError(group)
    if group in ('heavy_contact','chassis_heavy','flying_knee','spin_contact'):
        # Mild intentional saturation and sustained low-mid weight; keep a separate sharp onset.
        x+=.36*mode(t,178*v,.095)+.19*mode(t,346*v,.060)
        x=np.tanh(2.2*x/max(peak(x),1e-9))
    x-=np.mean(x)
    if not loop:
        k=int(.001*SR);q=min(int(.016*SR),n//8);x[:k]*=np.linspace(0,1,k);x[-q:]*=np.linspace(1,0,q)
    x*=lin(peak_db)/peak(x)
    return x

def metrics(x):
    n=len(x);w=min(n,2400);cs=np.cumsum(np.r_[0,x*x]);mean=(cs[w:]-cs[:-w])/w
    return dict(peak_dbfs=round(db(peak(x)),3),true_peak_est_dbtp=round(db(peak(sig.resample_poly(x,4,1))),3),rms_dbfs=round(db(rms(x)),3),max_50ms_rms_dbfs=round(db(np.sqrt(np.max(mean))),3),dc_abs=float(abs(np.mean(x))),clipped_samples=int(np.count_nonzero(np.abs(x)>=1)),finite=bool(np.isfinite(x).all()))
def writej(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--prior',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True); prior=pathlib.Path(a.prior)
    assert digest(prior.read_bytes())==PRIOR
    z=zipfile.ZipFile(prior);assert z.testzip() is None
    hashes=z.read('assets/audio/_delivery/AUDIO-007/SHA256SUMS.txt').decode().splitlines()
    for line in hashes:
        h,p=line.split('  ',1);assert digest(z.read(p))==h,p
    old=json.loads(z.read('assets/audio/_delivery/AUDIO-007/runtime_manifest.json')); rows=old['new_assets']+old['reused_assets']; oldw={}
    for row in rows:
        b=z.read(row['runtime_path']);assert digest(b)==row['runtime_sha256'];oldw[row['asset_id']]=row
    # Retain all 128 prior runtime cues in source bank; include only useful exact subset in this archive.
    want={'kick_power','fight_light','fight_heavy','guard_clack','parry_confirm','critical_flash','effective_flash','charge_loop','charge_ready','charge_release','boss_warning_a','boss_warning_b','area_warning','boost_loop','boost_start','wheel_scrape','launch_rise','resisted','immune','miss','grounded','plant_step','weight_shift','finisher_jjk','finisher_jl','engine_cutout','mechanical_fail','sputter_loop','rattle_loop','drag_loop','scrape_loop','detach_door','detach_hood','detach_wheel','glass_crack','glass_shatter','buckle_moderate','buckle_severe','buckle_terminal','pin_tap','wood_cascade'}
    reused=[]; new=[]; checks=[]; waves={}; oldwaves={}
    for row in rows:
        if row['cue_label'] not in want:continue
        p=out/row['runtime_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(row['runtime_path'])); assert digest(p.read_bytes())==row['runtime_sha256'];reused.append(row)
        oldwaves.setdefault(row['cue_label'],[]).append(sf.read(p)[0])
    seed=808000
    for g,c,d,pdb,gain,bus,priority,loop in SPEC:
        for i in range(1,c+1):
            seed+=1; x=synth(g,d,seed,pdb,loop); base=f'a008_{g}_{i:02d}.wav';sp=f'assets/audio/impact/AUDIO-008/v0.3/{g}/{base}';rp=f'assets/audio/runtime/AUDIO-008/v0.3/{g}/{base}'
            for path,fmt in [(sp,'PCM_24'),(rp,'PCM_16')]:
                p=out/path;p.parent.mkdir(parents=True,exist_ok=True);sf.write(p,x,SR,subtype=fmt)
            m,s=sf.read(out/sp);w,s2=sf.read(out/rp);met=metrics(w);error=peak(m-w);m_info=sf.info(out/sp);w_info=sf.info(out/rp)
            seam=abs(float(w[0]-w[-1]));window=4800;seam_rms=abs(db(rms(w[:window]))-db(rms(w[-window:]))) if loop else None
            check=dict(asset_id=f'AUDIO-008.{g}.{i:02d}',format=m_info.subtype=='PCM_24' and w_info.subtype=='PCM_16',sample_rate_channels=s==s2==SR and w.ndim==m.ndim==1,frame_count=len(w)==len(m)==round(d*SR),finite=met['finite'],peak_ceiling=met['true_peak_est_dbtp']<=-1,zero_clipping=met['clipped_samples']==0,dc=met['dc_abs']<.001,quantization_error=error<=1/32768+1e-6,endpoint=seam<.018 if loop else max(abs(w[0]),abs(w[-1]))<.0001,loop_local_rms=(seam_rms<3 if loop else True))
            check['pass']=all(v for k,v in check.items() if k!='asset_id');check.update(quantization_max_abs=error,seam_delta=seam,loop_boundary_rms_db=seam_rms);checks.append(check)
            assert check['pass'],check
            row=dict(request_id='AUDIO-008',asset_id=check['asset_id'],version='0.3',status='delivered_objective_test_only',cue_label=g,event_id=None,source_path=sp,source_sha256=digest((out/sp).read_bytes()),runtime_path=rp,runtime_sha256=digest((out/rp).read_bytes()),master_format='PCM_24 WAV',runtime_format='PCM_16 WAV',sample_rate_hz=SR,channels=1,frames=len(w),duration_s=d,loop=loop,loop_start_sample=0 if loop else None,loop_end_sample_exclusive=len(w) if loop else None,bus=bus,spatial_mode='mono_3d',gain_db=gain,min_distance_m=2,max_distance_m=32 if bus!='combat' else 25,randomization_group=g,priority=priority,group_voice_cap=1 if loop else 2,seed=seed,provenance='Original deterministic numerical DSP; no external recordings, samples, music or voices.',license=D+'/LICENSE.md',compatibility='v0.3 additive local cue proposal; lead mapping and runtime acceptance pending',metrics=met)
            new.append(row);waves.setdefault(g,[]).append(w)
    assert len({r['runtime_sha256'] for r in new})==len(new)
    writej(out/D/'runtime_manifest.json',dict(request_id='AUDIO-008',version='0.3',contract_version='0.3',status='delivered_objective_test_only',new_assets=new,reused_assets=reused,previous_archive_sha256=PRIOR,loop_convention='decoded frames; exclusive end',reuse_note='Runtime bytes only, original masters and IDs preserved in previous archives.'))
    writej(out/D/'master_manifest.json',dict(request_id='AUDIO-008',version='0.3',assets=[{k:r[k] for k in ['asset_id','source_path','source_sha256','master_format','sample_rate_hz','channels','frames','duration_s','loop','loop_start_sample','loop_end_sample_exclusive','seed','provenance','license']} for r in new]))
    # Use actual PCM16 files in calibrated reference. A single primary per target, conditional accents.
    recipes={ 'punch':[('clean_punch',0,-1)],'critical_punch':[('heavy_contact',0,-1),('critical_accent',.012,-9)],'snap_kick':[('snap_kick',0,-1)],'air_kick':[('air_kick',0,-1)],'spin':[('spin_motion',0,-9),('spin_contact',.16,-1)],'chassis_minor':[('chassis_light',0,-5),('metal_panel',.012,-12)],'chassis_major':[('chassis_heavy',0,-2),('metal_panel',.018,-9)],'engine_detached':[('chassis_heavy',0,-2),('metal_panel',.018,-9),('engine_detach',.13,-10)],'glass_fracture':[('chassis_light',0,-5),('glass_break',.025,-8)],'masonry_fracture':[('masonry_fracture',0,-5)],'floor_dent':[('concrete_slam',0,-3),('concrete_dent',.065,-12)],'area':[('area_release',0,-8),('spin_contact',.09,-1),('air_punch',.145,-5),('spin_contact',.22,-6)]}
    def add(y,x,t,gain,pan=0):
        k=int(t*SR);l=min(len(x),len(y)-k);assert k>=0 and l>0
        if y.ndim==1:y[k:k+l]+=x[:l]*lin(gain)
        else:y[k:k+l]+=x[:l,None]*lin(gain)*np.array([np.sqrt((1-pan)/2)*np.sqrt(2),np.sqrt((1+pan)/2)*np.sqrt(2)])
    recipe_results=[]
    for name,ls in recipes.items():
        for ids in itertools.product(*[range(len(waves[g])) for g,_,_ in ls]):
            y=np.zeros(2*SR)
            for (g,t,gain),idx in zip(ls,ids):add(y,waves[g][idx],t,gain-3)
            met=metrics(y);ok=met['true_peak_est_dbtp']<=-1 and met['clipped_samples']==0;assert ok,(name,ids,met)
            recipe_results.append(dict(recipe=name,variants=list(ids),**met,passed=ok))
    # Full demonstration: known old cue at its exact Yard07 event attenuation vs corrected and new.
    reel=np.zeros((44*SR,2));timeline=[]
    def cue(g,t,gain=None,idx=0,old=False,pan=0,dur=None):
        w=(oldwaves if old else waves)[g][idx];gain=(next(r['gain_db'] for r in (reused if old else new) if r['cue_label']==g) if gain is None else gain)
        if dur is not None:w=np.tile(w,math.ceil(dur*SR/len(w)))[:int(dur*SR)];w=w.copy();q=min(480,len(w)//4);w[:q]*=np.linspace(0,1,q);w[-q:]*=np.linspace(1,0,q)
        add(reel,w,t,gain-3,pan);timeline.append(dict(time_s=t,cue=g,old=old,event_gain_db=gain,master_db=-3,pan=pan))
    cue('fight_heavy',.4,-6,old=True);cue('fight_heavy',2,-1,old=True);cue('heavy_contact',3.6);cue('clean_punch',5);cue('guard_deflect',6.2);cue('parry_reward',7.3);cue('heavy_contact',8.6);cue('critical_accent',8.612);cue('attack_whiff',10);cue('snap_kick',11.1);cue('air_punch',12.3);cue('air_kick',13.5);cue('flying_knee',14.7);cue('heavy_land',15.1);cue('spin_motion',16);cue('spin_contact',16.16);cue('push_contact',17.6);cue('swing_hold',19,dur=1.5);cue('swing_release',20.55);cue('heavy_land',21.15);cue('area_release',23);cue('spin_contact',23.09,pan=-.25);cue('air_punch',23.145,-5,pan=.3);cue('spin_contact',23.22,-6,idx=1,pan=.2);cue('sheet_crush',25);cue('sheet_scuff',25.35);cue('glass_craze',26.4);cue('glass_break',27.5);cue('metal_panel',28.8);cue('masonry_hit',30);cue('masonry_fracture',31.1);cue('concrete_slam',32.6);cue('concrete_dent',32.665,-12);cue('chassis_light',34);cue('chassis_heavy',35.3);cue('metal_panel',35.318,-9);cue('engine_detach',35.43,-10);cue('engine_fail',37.3);cue('engine_cutout',38.1,old=True);cue('wheel_scrape',39.3,old=True,dur=1.7);cue('chassis_heavy',41.4,-4);cue('sheet_crush',42.3)
    assert peak(reel)<lin(-1);sf.write(out/D/'audition_reel.wav',reel,SR,subtype='PCM_16');writej(out/D/'audition_cues.json',timeline)
    # Equal-peak A/B avoids confounding texture and peak amplitude, and gain-only AB demonstrates actual attenuation.
    ab=np.zeros((8*SR,2));comparisons=[]
    for t,g,old in [(.4,'fight_heavy',True),(2,'heavy_contact',False),(4,'guard_clack',True),(5.6,'parry_reward',False)]:
        w=(oldwaves if old else waves)[g][0];w=w*lin(-9)/peak(w);add(ab,w,t,0);comparisons.append(dict(time_s=t,cue=g,old=old,**metrics(w)))
    sf.write(out/D/'equal_peak_ab.wav',ab,SR,subtype='PCM_16')
    # Offline stress model: all eligible requests vs bounded actual waveforms; preserve player primary.
    # Not a lookahead runtime limiter. Start one primary + high-priority accents, group distant secondaries.
    events=[]
    for j in range(30):
        g=['heavy_contact','parry_reward','chassis_heavy','spin_contact','sheet_crush','glass_break','masonry_fracture','metal_panel','sheet_scuff','concrete_slam'][j%10]
        t=.25+(j%6)*.035;gain=next(r['gain_db'] for r in new if r['cue_label']==g)-3-(0 if j<3 else 3+(j%4)*2);events.append(dict(id=j,cue=g,t=t,gain_db=gain,priority=110-j,primary=j<3))
    un=np.zeros(2*SR);primary=np.zeros_like(un);secondary=np.zeros_like(un)
    for e in events:add(un,waves[e['cue']][e['id']%len(waves[e['cue']])],e['t'],e['gain_db'])
    chosen=events[:10];
    for e in chosen:add(primary if e['primary'] else secondary,waves[e['cue']][e['id']%len(waves[e['cue']])],e['t'],e['gain_db'])
    # preserve first three only if summed primary peak safe; otherwise shared primary trim, documented.
    p_trim=min(1,lin(-4)/peak(primary));primary*=p_trim
    scale=1.0
    while peak(primary+scale*secondary)>lin(-2.5):scale*=.90
    bounded=primary+scale*secondary;assert metrics(bounded)['true_peak_est_dbtp']<-1
    sf.write(out/D/'overlap_reference.wav',bounded,SR,subtype='PCM_16')
    val=dict(request_id='AUDIO-008',environment={'numpy':np.__version__,'scipy':__import__('scipy').__version__,'soundfile':sf.__version__},prior_archive={'sha256':PRIOR,'crc_pass':True,'listed_hashes':len(hashes),'runtime_rows_verified':len(rows),'reused_count':len(reused)},asset_pairs=checks,asset_passed=len(checks),layer_recipes=recipe_results,layer_passed=len(recipe_results),equal_peak_ab=comparisons,reel={},stress=dict(requests=len(events),admitted=len(chosen),primary_admitted=3,primary_trim_db=db(p_trim),secondary_trim_db=db(scale),unbounded=metrics(un),bounded=metrics(bounded),note='offline sum and conservative trim; no actual runtime scheduler, distance/panning model or listening tested'),scope='Offline numeric measurements only; no Godot playback, actual speaker/headphone or creative approval.')
    # True peak separately by channel (flattened interleaving is not a valid true peak estimate).
    val['reel']=dict(peak_dbfs=db(peak(reel)),true_peak_est_dbtp=max(metrics(reel[:,i])['true_peak_est_dbtp'] for i in range(2)),rms_dbfs=db(rms(reel)),clipped_samples=int(np.count_nonzero(abs(reel)>=1)),duration_s=len(reel)/SR)
    writej(out/D/'validation.json',val);writej(out/D/'recipes.json',recipes)
    print(json.dumps({k:val[k] for k in ['prior_archive','asset_passed','layer_passed','equal_peak_ab','reel','stress']},indent=2));print('GROUPS',len(SPEC),'ASSETS',len(new),'LOOPS',sum(r['loop'] for r in new))
if __name__=='__main__':main()
