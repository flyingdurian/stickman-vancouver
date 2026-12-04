"""AUDIO-003 original deterministic procedural audio; no recordings or external samples.
Run: python generate_audio.py OUTPUT_ROOT. Requires numpy, scipy, soundfile.
All lengths and loop indices are 48 kHz sample frames, exclusive end.
"""
from pathlib import Path
import sys, json, hashlib, math, platform
import numpy as np
from scipy import signal
import scipy, soundfile as sf
SR=48000
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('audio003_output')
BASE='assets/audio'; MASTER=f'{BASE}/physics_crowd/v0.3'; RUNTIME=f'{BASE}/runtime/v0.3/audio003'; DELIVERY=f'{BASE}/_delivery/AUDIO-003'
for p in (MASTER,RUNTIME,DELIVERY): (ROOT/p).mkdir(parents=True,exist_ok=True)
PROV='Original deterministic procedural synthesis for STICKMAN: VANCOUVER AUDIO-003; no external recordings, samples, speech, music or third-party game audio.'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(path,x): (ROOT/path).write_text(json.dumps(x,indent=2,ensure_ascii=False,default=lambda o:o.item() if isinstance(o,np.generic) else str(o))+'\n')
def tt(n):return np.arange(n)/SR
def band(r,n,lo,hi):
    x=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),r.standard_normal(n))
    return x/(np.sqrt(np.mean(x*x))+1e-12)
def env(t,a,d):return (1-np.exp(-t/max(a,.0001)))*np.exp(-t/d)
def modal(t,r,fs,decay,amp=1):
    y=np.zeros_like(t)
    for k,f in enumerate(fs):
        f*=r.uniform(.94,1.06); y+=amp/(1+k*.65)*np.sin(2*np.pi*f*t)*env(t,.0015,decay*r.uniform(.7,1.3)/(1+.17*k))
    return y

def burst(r,n,lo,hi,a,d):return band(r,n,lo,hi)*env(tt(n),a,d)
def put(y,x,at):
    start=int(at*SR); k=min(len(x),len(y)-start)
    if k>0:y[start:start+k]+=x[:k]

def one(kind,r,variant):
    dur={'bump':.27,'contact':.32,'guard':.29,'miss':.28,'cloth':.37,'tumble':.95,'landing':.48,'prop_small':.52,'prop_large':.86,'car_light':.7,'car_heavy':1.25,'door_force':.55,'glass':.77}[kind]*r.uniform(.87,1.14)
    n=int(dur*SR); t=tt(n); y=np.zeros(n)
    if kind=='bump':
        y=.82*modal(t,r,[95,155,245],.047)+.37*burst(r,n,130,600,.004,.045)+.13*burst(r,n,800,2200,.002,.015)
    elif kind=='contact':
        y=.76*modal(t,r,[73,125,210],.065)+.56*burst(r,n,330,1600,.0015,.029)+.28*burst(r,n,1600,5300,.0008,.012)
    elif kind=='guard':
        y=.35*modal(t,r,[150,290,510],.032)+.78*burst(r,n,650,3200,.001,.023)+.19*burst(r,n,2800,6800,.0007,.009)
        put(y,.19*burst(r,n,500,1800,.004,.035),.035+r.uniform(0,.015))
    elif kind=='miss':
        u=t/dur; e=np.sin(np.pi*np.clip((u-.03)/.8,0,1))**2
        y=e*(.6*band(r,n,350,1500)*(1-u)+.48*band(r,n,1300,6300)*u); y*=np.exp(-2.4*u)
    elif kind=='cloth':
        for at,amp in [(0,.6),(.055,.4),(.15,.22)]:
            put(y,amp*burst(r,n,450,3600,.014,.045),at*r.uniform(.8,1.2))
        y+=.12*burst(r,n,120,550,.018,.09)
    elif kind=='tumble':
        for k in range(4):
            at=[.005,.16,.36,.57][k]*r.uniform(.88,1.08); amp=[.78,.55,.39,.25][k]
            put(y,amp*(modal(t,r,[75+18*k,130+20*k],.06)+.55*burst(r,n,180,1300,.004,.043)),at)
            put(y,amp*.22*burst(r,n,700,4500,.011,.07),at+.035)
    elif kind=='landing':
        y=.85*modal(t,r,[56,92,163],.083)+.52*burst(r,n,110,950,.004,.06)+.16*burst(r,n,900,3800,.003,.035)
        put(y,.22*burst(r,n,400,1900,.007,.05),.07)
    elif kind=='prop_small':
        y=.46*modal(t,r,[420,840,1310,2400],.08)+.5*burst(r,n,1200,6500,.001,.018)
        for k in range(3):put(y,(.25/(k+1))*modal(t,r,[630,1130,2200],.035),.058*(k+1)*r.uniform(.8,1.3))
    elif kind=='prop_large':
        y=.8*modal(t,r,[64,111,180,310],.16)+.46*burst(r,n,100,1200,.003,.085)+.22*burst(r,n,900,4200,.002,.043)
        put(y,.27*modal(t,r,[95,220,440],.1),.15*r.uniform(.8,1.2));put(y,.16*burst(r,n,300,1800,.01,.08),.25)
    elif kind=='car_light':
        y=.58*modal(t,r,[104,182,370,620,1050],.095)+.54*burst(r,n,270,2900,.0015,.06)+.21*burst(r,n,2300,6800,.001,.023)
        put(y,.3*modal(t,r,[210,480,930],.07),.07*r.uniform(.75,1.3))
    elif kind=='car_heavy':
        y=.9*modal(t,r,[48,76,125,205,380],.19)+.66*burst(r,n,100,1800,.002,.14)+.29*burst(r,n,1700,6500,.003,.06)
        for k in range(3):put(y,(.36/(k+1))*(modal(t,r,[165,320,550,1100],.10)+.5*burst(r,n,550,4700,.003,.05)),.08+.13*k+r.uniform(0,.04))
        y+=.14*burst(r,n,400,3300,.025,.24)
    elif kind=='door_force':
        y=.55*modal(t,r,[180,350,680],.056)+.36*burst(r,n,500,3800,.002,.026)
        put(y,.7*(modal(t,r,[115,245,520],.07)+.4*burst(r,n,450,3200,.003,.04)),.12*r.uniform(.8,1.2))
        put(y,.18*burst(r,n,1000,6500,.003,.04),.23)
    elif kind=='glass':
        y=.62*burst(r,n,2000,10500,.0008,.033)+.32*modal(t,r,[2200,3300,4800,7100],.08)
        for k in range(18):
            at=r.uniform(.025,.55); amp=r.uniform(.04,.18)*np.exp(-at*3)
            put(y,amp*(modal(t[:4800],r,[r.uniform(1800,4200),r.uniform(4500,8500)],.026)+.4*burst(r,4800,3200,11000,.001,.018)),at)
    # Trim endpoints smoothly; no DC offset, no hard transient truncation.
    y=signal.sosfilt(signal.butter(2,35,btype='highpass',fs=SR,output='sos'),y)
    y*=np.minimum(1,t/.002)*np.minimum(1,(dur-t)/.035); y[-1]=0; y[0]=0
    return y

def periodic_noise(r,n,lo,hi):
    f=np.fft.rfftfreq(n,1/SR); X=np.fft.rfft(r.standard_normal(n)); hp=(f/lo)**2/np.sqrt(1+(f/lo)**4); lp=1/np.sqrt(1+(f/hi)**6); X*=hp*lp; X[0]=0
    x=np.fft.irfft(X,n=n);return x/(np.std(x)+1e-12)
def circ_add(y,x,start):
    n=len(y); start%=n; k=min(len(x),n-start);y[start:start+k]+=x[:k];
    if len(x)>k:y[:len(x)-k]+=x[k:]
def loop(kind,r,variant):
    sec={'scrape':3,'crowd_murmur':12,'crowd_shuffle':10,'crowd_festival':14}[kind]; n=sec*SR;t=tt(n)
    if kind=='scrape':
        u=2*np.pi*t/sec
        y=(.44*periodic_noise(r,n,280,1500)+.24*periodic_noise(r,n,1700,6200))*(.72+.15*np.sin(u*7)+.09*np.sin(u*19+.7))
        for k in range(5):
            f=round(r.uniform(350,1500)*sec)/sec
            y+=.06*np.sin(2*np.pi*f*t+(.35+.12*k)*np.sin(u*(k+3)))*(.65+.22*np.sin(u*(k+5)+k))
        return y
    # Diffuse nonlexical crowd sound: filtered stochastic grains, no vocal recording, no speech synthesis.
    common=np.zeros(n); sides=np.zeros((n,2))
    if kind=='crowd_murmur':
        common=.14*periodic_noise(r,n,120,900)+.065*periodic_noise(r,n,700,2800)
        for i in range(200):
            length=int(r.uniform(.14,.58)*SR); q=tt(length); w=np.sin(np.pi*np.arange(length)/(length-1))**2
            f1=r.uniform(250,720);f2=r.uniform(850,1800)
            grain=(.7*band(r,length,f1*.65,f1*1.5)+.28*band(r,length,f2*.7,f2*1.3))*w*r.uniform(.035,.095)
            pan=r.uniform(-.85,.85);at=int(r.integers(n));circ_add(sides[:,0],grain*np.sqrt((1-pan)/2),at);circ_add(sides[:,1],grain*np.sqrt((1+pan)/2),at+int(r.integers(-22,23)))
    elif kind=='crowd_shuffle':
        common=.07*periodic_noise(r,n,100,700)+.035*periodic_noise(r,n,800,3000)
        for i in range(150):
            length=int(r.uniform(.08,.23)*SR);q=tt(length);g=(.65*burst(r,length,100,700,.004,.035)+.38*burst(r,length,850,4500,.009,.052))*np.sqrt(np.maximum(0,np.sin(np.pi*np.arange(length)/(length-1))))*r.uniform(.045,.16)
            at=int(r.integers(n));pan=r.uniform(-.95,.95);circ_add(sides[:,0],g*np.sqrt((1-pan)/2),at);circ_add(sides[:,1],g*np.sqrt((1+pan)/2),at)
    else:
        u=2*np.pi*t/sec; swell=.47+.23*np.sin(u*2+.6)+.11*np.sin(u*5-1)
        common=(.11*periodic_noise(r,n,200,1200)+.045*periodic_noise(r,n,1000,3000))*swell
        for i in range(95):
            length=int(r.uniform(.12,.42)*SR);w=np.sin(np.pi*np.arange(length)/(length-1))**2
            g=(.65*band(r,length,350,1350)+.28*band(r,length,1500,3900))*w*r.uniform(.045,.13)
            at=int(r.integers(n));pan=r.uniform(-.9,.9);circ_add(sides[:,0],g*np.sqrt((1-pan)/2),at);circ_add(sides[:,1],g*np.sqrt((1+pan)/2),at)
        # Sparse diffuse clap-like festival texture; no words or music.
        for i in range(32):
            length=int(.11*SR);g=.09*burst(r,length,600,4500,.001,.016);g[-240:]*=np.linspace(1,0,240);at=int(r.integers(n));pan=r.uniform(-.8,.8);circ_add(sides[:,0],g*np.sqrt((1-pan)/2),at);circ_add(sides[:,1],g*np.sqrt((1+pan)/2),at)
    for c in range(2):sides[:,c]+=common+.025*periodic_noise(r,n,350,3500)
    return sides

def choose_seam(x):
    # Circularly rotate complete periodic signal to low value/slope discontinuity;
    # no destructive fades or deleted frames. Pick a seam with balanced local RMS.
    a=x[:,None] if x.ndim==1 else x;n=len(a); w=960; candidates=np.arange(w,n-w,239)
    best=None
    for k in candidates:
        before=a[k-w:k];after=a[k:k+w]; rms1=np.sqrt(np.mean(before**2)+1e-14);rms2=np.sqrt(np.mean(after**2)+1e-14)
        jump=np.max(np.abs(a[k]-a[k-1]));slope=np.max(np.abs((a[k+1]-a[k])-(a[k-1]-a[k-2])))
        score=(jump+.4*slope)/(np.std(a)+1e-12)+.4*abs(20*np.log10(rms1/rms2))
        if best is None or score<best[0]:best=(score,k)
    return np.roll(x,-best[1],axis=0),int(best[1])

# kind, count, bus, suggested gain dB, distance min/max m, priority 1-100, group voice cap, target peak dBFS
GROUPS=[('bump',4,'combat',-12,1,18,55,6,-10),('contact',4,'combat',-6,1,28,90,5,-4),('guard',4,'combat',-8,1,25,88,4,-6),('miss',4,'combat',-12,1,16,65,4,-10),('cloth',3,'foley',-14,1,14,45,4,-12),('tumble',3,'foley',-8,1,25,70,3,-6),('landing',3,'foley',-8,1,25,78,4,-5),('prop_small',3,'foley',-11,1,20,50,4,-9),('prop_large',3,'foley',-7,2,36,75,3,-5),('car_light',3,'vehicles',-8,2,35,85,3,-5),('car_heavy',3,'vehicles',-5,3,65,95,2,-3),('scrape',3,'vehicles',-12,2,35,72,2,-10),('door_force',3,'vehicles',-8,1,25,82,2,-6),('glass',3,'vehicles',-9,1,30,80,2,-6),('crowd_murmur',1,'ambience',-14,None,None,30,1,-12),('crowd_shuffle',1,'ambience',-18,None,None,25,1,-15),('crowd_festival',1,'ambience',-17,None,None,28,1,-14)]

def metrics(p,loopflag):
    x,sr=sf.read(p,always_2d=True);info=sf.info(p); peak=float(np.max(np.abs(x))); peak_db=20*np.log10(max(peak,1e-12));tp=float(np.max(np.abs(signal.resample_poly(x,4,1,axis=0))));rms=float(np.sqrt(np.mean(x*x)))
    m={'frames':len(x),'sample_rate':sr,'channels':x.shape[1],'subtype':info.subtype,'peak_dbfs':round(peak_db,4),'estimated_4x_true_peak_dbtp':round(20*np.log10(max(tp,1e-12)),4),'rms_dbfs':round(20*np.log10(max(rms,1e-12)),4),'clipped_samples':int(np.count_nonzero(np.abs(x)>=.999969)),'dc_max':float(np.max(np.abs(np.mean(x,axis=0)))),'finite':bool(np.isfinite(x).all())}
    if loopflag:
        w=960; delta=float(np.max(np.abs(x[0]-x[-1]))); q=float(np.quantile(np.abs(np.diff(x,axis=0)),.99));a=np.sqrt(np.mean(x[:w]**2)+1e-15);b=np.sqrt(np.mean(x[-w:]**2)+1e-15)
        m.update(seam_delta=delta,interior_adjacent_delta_p99=q,seam_delta_to_p99=delta/max(q,1e-12),seam_20ms_rms_delta_db=abs(float(20*np.log10(a/b))))
    else:m.update(endpoint_max=float(np.max(np.abs(x[[0,-1]]))))
    return m

def test(m,loopflag,channels,subtype):
    checks={'format':m['sample_rate']==SR and m['channels']==channels and m['subtype']==subtype,'finite':m['finite'],'peak':m['peak_dbfs']<=-1 and m['estimated_4x_true_peak_dbtp']<=-1,'no_clipping':m['clipped_samples']==0,'dc':m['dc_max']<.003}
    if loopflag:checks.update(seam_delta=m['seam_delta_to_p99']<=1,local_rms=m['seam_20ms_rms_delta_db']<=2)
    else:checks.update(endpoints=m['endpoint_max']<=2/32768)
    return checks

def main():
    rows=[]; reports=[]; groupfiles={}; signals={}
    for gi,(kind,count,bus,gain,dmin,dmax,priority,cap,peak) in enumerate(GROUPS):
        groupfiles[kind]=[]
        for i in range(count):
            seed=303000+gi*100+i; r=np.random.default_rng(seed); lp=kind=='scrape' or kind.startswith('crowd_'); stereo=kind.startswith('crowd_');channels=2 if stereo else 1
            x=loop(kind,r,i) if lp else one(kind,r,i)
            seam=None
            if lp:x,seam=choose_seam(x)
            x=x/np.max(np.abs(x))*10**(peak/20)
            name=f'{kind}_{i+1:02}.wav'; rel=f'{kind}/{name}'; master=f'{MASTER}/{rel}'; runtime=f'{RUNTIME}/{rel}'
            for path,sub in [(master,'PCM_24'),(runtime,'PCM_16')]:
                p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);sf.write(p,x,SR,subtype=sub)
            m=metrics(ROOT/master,lp);v=metrics(ROOT/runtime,lp); cm=test(m,lp,channels,'PCM_24');cv=test(v,lp,channels,'PCM_16')
            frame_match=m['frames']==v['frames']==len(x); samples_master=sf.read(ROOT/master)[0]; samples_runtime=sf.read(ROOT/runtime)[0]; err=float(np.max(np.abs(samples_master-samples_runtime))); quant=err<=1/32768+1e-7
            assetid=f'AUDIO-003.{kind}.{i+1:02}'
            row={'request_id':'AUDIO-003','asset_id':assetid,'version':'0.3','status':'delivered_tested_objectively_pending_listening','cue_label':kind,'event_id':None,'event_id_note':'Local cue label only; lead maps to existing event or confirmed physics transition. No new shared event ID approved.','source_path':master,'source_sha256':sha(ROOT/master),'runtime_path':runtime,'runtime_sha256':sha(ROOT/runtime),'master_format':'PCM_24 WAV','runtime_format':'PCM_16 WAV','sample_rate_hz':SR,'channels':channels,'frames':len(x),'duration_s':len(x)/SR,'loop':lp,'loop_start_sample':0 if lp else None,'loop_end_sample_exclusive':len(x) if lp else None,'bus':bus,'spatial_mode':'stereo_nonspatial' if stereo else 'mono_3d','gain_db':gain,'min_distance_m':dmin,'max_distance_m':dmax,'randomization_group':kind,'priority':priority,'group_voice_cap':cap,'seed':seed,'provenance':PROV,'license':'See AUDIO-003 LICENSE.md; no third-party source assets.','compatibility':'Interface v0.3; proposed new isolated paths; PCM WAV; engine integration untested.'}
            rows.append(row);groupfiles[kind].append(runtime);signals[assetid]=samples_runtime
            reports.append({'asset_id':assetid,'master':m,'runtime':v,'checks_master':cm,'checks_runtime':cv,'frame_match':frame_match,'max_quantization_error':err,'quantization_pass':quant,'rotation_frames':seam,'passed':all(cm.values()) and all(cv.values()) and frame_match and quant})
    # Distinct variants: exact hash uniqueness, same-group aligned first 100 ms correlation (descriptive + threshold).
    var=[]
    for kind,paths in groupfiles.items():
        xs=[signals[r['asset_id']] for r in rows if r['cue_label']==kind]; corr=[]
        for i,a in enumerate(xs):
            for b in xs[i+1:]:
                k=min(4800,len(a),len(b));aa=a[:k].ravel();bb=b[:k].ravel();corr.append(abs(float(np.corrcoef(aa,bb)[0,1])))
        if corr:var.append({'group':kind,'count':len(xs),'max_abs_aligned_100ms_corr':max(corr),'pass':max(corr)<.98})
    manifest={'request_id':'AUDIO-003','version':'0.3','contract_version':'0.3','status':'proposed_paths_delivered_tested_not_integrated','master_root':MASTER,'runtime_root':RUNTIME,'source_provenance':PROV,'loop_convention':'decoded 48 kHz sample frames, exclusive end; Web Audio seconds = frame / 48000','assets':rows}
    dump(f'{RUNTIME}/manifest.json',manifest)
    dump(f'{MASTER}/manifest.json',{'request_id':'AUDIO-003','version':'0.3','status':'delivered_tested_not_accepted','assets':[{k:r[k] for k in ('asset_id','version','source_path','source_sha256','master_format','sample_rate_hz','channels','frames','duration_s','loop','loop_start_sample','loop_end_sample_exclusive','seed','provenance','license','status')} for r in rows]})
    # A/B guard/contact/miss, collisions, other events, crowd layer comparison and seam previews.
    reel=[];cues=[];pos=0
    def add(name,x):
        nonlocal pos
        if x.ndim==1:x=np.stack([x,x],axis=1)
        cues.append({'label':name,'start_s':pos/SR,'end_s':(pos+len(x))/SR});reel.extend([x,np.zeros((int(.16*SR),2))]);pos+=len(x)+int(.16*SR)
    for kind,*_ in GROUPS:
        rs=[r for r in rows if r['cue_label']==kind];r=rs[0];x=signals[r['asset_id']]
        if r['loop']:x=np.concatenate([x[-SR:],x[:SR]])
        add(kind+' (loop seam at +1 s)' if r['loop'] else kind,x)
        if kind in ('contact','guard','miss','car_light','car_heavy'):add(kind+' variant 2',signals[rs[1]['asset_id']])
    crowd=[signals[r['asset_id']] for r in rows if r['cue_label'].startswith('crowd_')];add('crowd layers combined, preview only',sum(x[:4*SR]*10**(-5/20) for x in crowd))
    reelx=np.concatenate(reel);sf.write(ROOT/f'{DELIVERY}/audition_reel.wav',reelx,SR,subtype='PCM_16');dump(f'{DELIVERY}/audition_cues.json',cues)
    hashes_unique=len({r['source_sha256'] for r in rows})==len(rows) and len({r['runtime_sha256'] for r in rows})==len(rows)
    refs=all(sha(ROOT/r['source_path'])==r['source_sha256'] and sha(ROOT/r['runtime_path'])==r['runtime_sha256'] for r in rows)
    result={'request_id':'AUDIO-003','version':'0.3','environment':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'soundfile':sf.__version__},'assets':len(rows),'loops':sum(r['loop'] for r in rows),'one_shots':sum(not r['loop'] for r in rows),'masters_bytes':sum((ROOT/r['source_path']).stat().st_size for r in rows),'runtime_bytes':sum((ROOT/r['runtime_path']).stat().st_size for r in rows),'highest_runtime_peak_dbfs':max(r['runtime']['peak_dbfs'] for r in reports),'highest_runtime_estimated_true_peak_dbtp':max(r['runtime']['estimated_4x_true_peak_dbtp'] for r in reports),'loop_max_seam_delta':max(r['runtime']['seam_delta'] for r in reports if 'seam_delta' in r['runtime']),'loop_max_rms_delta_db':max(r['runtime']['seam_20ms_rms_delta_db'] for r in reports if 'seam_delta' in r['runtime']),'variants':var,'hashes_unique':hashes_unique,'manifest_references_verified':refs,'per_asset':reports,'passed':sum(r['passed'] for r in reports),'subjective_listening':'NOT RUN; no headphone/speaker playback access','engine_playback':'NOT RUN; lead owned','audition_duration_s':len(reelx)/SR,'audition_peak_dbfs':20*np.log10(np.max(np.abs(reelx))),'all_pass':all(r['passed'] for r in reports) and all(x['pass'] for x in var) and hashes_unique and refs}
    dump(f'{DELIVERY}/validation.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('per_asset','variants')},indent=2));
    if not result['all_pass']:
        print('FAIL',[(r['asset_id'],r['checks_master'],r['checks_runtime'],r['max_quantization_error']) for r in reports if not r['passed']]);print(var);sys.exit(1)
if __name__=='__main__':main()
