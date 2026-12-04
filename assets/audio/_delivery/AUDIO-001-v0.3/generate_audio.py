from pathlib import Path
import numpy as np, scipy.signal as s, soundfile as sf, json, hashlib, math, sys
from collections import defaultdict
SR=48000
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
BASE=ROOT/'assets/audio'; BASE.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(260203)
records=defaultdict(list); measurements=[]
BANKS={'rain_city':'A','vehicle':'B','footsteps':'C','emergency':'D','combat':'E','vancouver':'F','ui':'G'}
BUS={'rain_city':'ambience','vehicle':'vehicles','footsteps':'foley','emergency':'emergency','combat':'combat','vancouver':'ambience','ui':'ui'}
def t_for(d): return np.arange(round(SR*d))/SR
def db(a): return round(float(20*np.log10(max(float(a),1e-12))),2)
def norm(x): return x/(np.std(x)+1e-12)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def band(n,lo,hi,periodic=False):
    x=rng.standard_normal(n)
    if periodic:
        f=np.fft.rfftfreq(n,1/SR); z=np.fft.rfft(x)
        h=(1+(lo/np.maximum(f,0.01))**6)**-.5*(1+(f/hi)**8)**-.5;h[0]=0
        return norm(np.fft.irfft(z*h,n=n))
    sos=s.butter(3,[lo,hi],btype='bandpass',fs=SR,output='sos')
    return norm(s.sosfilt(sos,x))
def env(t,a,d): return (1-np.exp(-t/a))*np.exp(-t/d)
def fade(x,ms=8):
    k=min(round(SR*ms/1000),len(x)//2); w=np.sin(np.linspace(0,np.pi/2,k))**2
    x[:k]*=w.reshape((-1,)+(1,)*(x.ndim-1));x[-k:]*=w[::-1].reshape((-1,)+(1,)*(x.ndim-1));return x
def add_at(dst,src,i,pan=0,wrap=False):
    if dst.ndim==2 and src.ndim==1: src=src[:,None]*np.array([np.sqrt((1-pan)/2),np.sqrt((1+pan)/2)])
    if wrap:
        k=min(len(src),len(dst)-i);dst[i:i+k]+=src[:k];dst[:len(src)-k]+=src[k:]
    else:
        k=min(len(src),len(dst)-i);dst[i:i+k]+=src[:k]
def stereo(mid,side):return np.column_stack([mid+.65*side,mid-.65*side])
def tone(t,f,decay=0,phase=0):return np.sin(2*np.pi*f*t+phase)* (np.exp(-t/decay) if decay else 1)
def emit(bank,name,x,loop,peak,group,desc,gain=-6,dist=(1,35),extra=None):
    x=np.asarray(x,dtype=float); x-=np.mean(x,axis=0)* (1 if loop else 0)
    if not loop: fade(x,4)
    x*=10**(peak/20)/max(np.max(np.abs(x)),1e-12)
    folder=BASE/bank;folder.mkdir(parents=True,exist_ok=True);p=folder/(name+'.wav')
    sf.write(p,x,SR,subtype='PCM_24'); y,sr=sf.read(p,always_2d=True);n=len(y)
    d=np.diff(y,axis=0); step=np.abs(y[0]-y[-1]); q=np.quantile(np.abs(d),.99,axis=0); ratio=float(max(step/np.maximum(q,1e-10))) if loop else None
    # oversampled true-peak estimate, using wrap padding for loops
    pad=np.concatenate([y[-64:],y,y[:64]],axis=0) if loop else y
    tp=np.max(np.abs(s.resample_poly(pad,4,1,axis=0)))
    w=min(SR//20,n//4); rms=lambda z:np.sqrt(np.mean(z*z,axis=0))
    boundary_db=float(max(abs(20*np.log10((rms(y[:w])+1e-10)/(rms(y[-w:])+1e-10))))) if loop else None
    sample_peak=db(np.max(abs(y))); true_peak=db(tp); clip=int(np.count_nonzero(abs(y)>=1-1/2**23)); onset=db(np.max(abs(y[:1]))); tail=db(np.max(abs(y[-1:])))
    # compare loop step with within-loop 99th percentile sample differences; not a listening test.
    passed=sr==SR and sf.info(p).subtype=='PCM_24' and sample_peak<=-1 and true_peak<=-1 and clip==0 and (ratio<=1.5 if loop else onset<=-90 and tail<=-90)
    path=p.relative_to(ROOT).as_posix(); id='AUDIO-001'+BANKS[bank]+'.'+name
    rec={'asset_id':id,'request_id':'AUDIO-001'+BANKS[bank],'version':'0.3','event_id':id,'event_id_status':'asset-local candidate; lead maps to runtime','source_path':path,'description':desc,'sample_rate_hz':sr,'encoding':'PCM_24','channels':y.shape[1],'frames':n,'duration_s':round(n/sr,6),'loop':loop,'loop_start_sample':0 if loop else None,'loop_end_sample':n if loop else None,'gain_suggestion_db':gain,'randomization_group':group,'min_distance_m':dist[0] if dist else None,'max_distance_m':dist[1] if dist else None,'bus':BUS[bank],'provenance':'Original deterministic procedural sound design; no external samples; see assets/audio/AUDIO-001_LICENSE.md','license':'Original generated audio; intended for unrestricted project/commercial use; see license note','sha256':sha(p),'status':'delivered; objective validation '+('pass' if passed else 'fail')+'; listening approval pending','compatibility':'Engine-neutral 48 kHz PCM; stereo beds / mono point sources; no runtime integration','known_limitations':'Synthetic candidate, not field recorded or listening-approved'}
    if extra:rec.update(extra)
    records[bank].append(rec)
    measurements.append({'path':path,'frames':n,'channels':y.shape[1],'sample_peak_dbfs':sample_peak,'estimated_true_peak_dbtp':true_peak,'rms_dbfs':db(np.sqrt(np.mean(y*y))),'clipped_samples':clip,'loop_boundary_step_over_p99':round(ratio,4) if loop else None,'loop_50ms_rms_difference_db':round(boundary_db,2) if loop else None,'first_sample_dbfs':onset,'last_sample_dbfs':tail,'objective_pass':bool(passed)})
    print(name, sample_peak, true_peak, 'seam',None if ratio is None else round(ratio,2),passed,flush=True)
# A: fine rain, diffuse traffic, harbour wash. All events wrap, not a fade-to-zero join.
for name,d in [('rain_light',24),('rain_steady',24)]:
    t=t_for(d);n=len(t);strength=1 if name=='rain_light' else 1.8
    mod=1+.13*np.sin(2*np.pi*3*t/d)+.08*np.sin(2*np.pi*7*t/d+.8)
    mid=(.32*band(n,170,2200,True)+.43*band(n,1200,11000,True))*mod
    side=.24*band(n,400,12500,True)
    x=stereo(mid,side)
    for _ in range(int(d*68*strength)):
        dt=t_for(rng.uniform(.012,.045)); drop=(.64*band(len(dt),1200,8500)+.36*tone(dt,rng.uniform(1400,4200),.008))*env(dt,.0015,rng.uniform(.004,.014))*rng.uniform(.08,.45)*strength
        add_at(x,drop,int(rng.integers(n)),rng.uniform(-.95,.95),True)
    emit('rain_city',name,x,True,-9,'rain_intensity','Fine wet pavement rainfall with irregular foreground drops; '+name.replace('_',' '),-7,None,{'weather_intensity_suggestion':.3 if strength==1 else .75})
d=32;t=t_for(d);n=len(t)
x=stereo(.20*band(n,55,350,True)+.10*band(n,180,1600,True),.13*band(n,120,2200,True))
for i in range(8):
    c=rng.uniform(0,d); delta=(t-c+d/2)%d-d/2; width=rng.uniform(.9,2.5); e=np.exp(-.5*(delta/width)**2); pan=np.tanh(delta/width)*rng.choice([-1,1]); b=band(n,110,2300,True)*.16+band(n,55,240,True)*.23
    # phase-continuous Doppler-like resonant texture masked by pass envelope; no hard splice
    x+=np.column_stack([e*b*np.sqrt((1-pan)/2),e*b*np.sqrt((1+pan)/2)])
emit('rain_city','distant_light_traffic',x,True,-12,'traffic_bed','Diffuse wet-road pass-bys with left/right movement, no foreground horn',-8,None)
d=28;t=t_for(d);n=len(t);sw=(.62+.22*np.sin(2*np.pi*5*t/d)+.10*np.sin(2*np.pi*9*t/d+.6))
x=stereo(sw*(.37*band(n,70,550,True)+.24*band(n,400,2900,True))+.09*band(n,30,110,True),.18*band(n,100,1900,True)*sw)
for _ in range(40):
    dt=t_for(rng.uniform(.08,.30));z=band(len(dt),250,3900)*env(dt,.02,.065)*rng.uniform(.04,.25);add_at(x,z,int(rng.integers(n)),rng.uniform(-1,1),True)
emit('rain_city','harbour_waterfront',x,True,-11,'waterfront_bed','Sheltered shoreline wash and irregular water against quay',-8,None)
# B: mechanically coherent inline-four-like firing pulse bank. Same spectral family, different RPM/load.
for name,rpm,load,peak in [('engine_idle',840,.22,-9),('engine_load',2160,.8,-5),('engine_rev',3840,.95,-4)]:
    d=5;t=t_for(d);n=len(t);f=rpm/30;phase=2*np.pi*f*t+.065*np.sin(2*np.pi*2*t/d)+.025*np.sin(2*np.pi*11*t/d)
    x=np.zeros(n)
    for h in range(1,24):
        a=(1/h**(.85-.22*load))*(.75+.25*np.cos(h*1.3))*np.exp(-h/22)
        x+=a*np.sin(h*phase+.12*h*h)
    x+=.26*np.sin(phase/2)+.16*band(n,45,420,True)+(.045+.16*load)*band(n,400,3600,True)*(1+.25*np.cos(phase))
    x=np.tanh(x*(.8+.45*load))*(.96+.04*np.sin(2*np.pi*3*t/d))
    emit('vehicle',name,x,True,peak,'engine_layers',f'Four-cylinder-style firing harmonics and mechanical texture at nominal {rpm} RPM',-5,(2,65),{'nominal_rpm':rpm,'rpm_norm_suggestion':rpm/6000,'load_norm_suggestion':load})
t=t_for(2.4);f=28+104*np.sin(np.pi*t/t[-1])**1.7;ph=2*np.pi*np.cumsum(f)/SR;x=sum(np.sin(h*ph+.11*h*h)/h**.75 for h in range(1,14))+.17*band(len(t),180,2600);x=np.tanh(x)*env(t,.09,1.5);fade(x,110)
emit('vehicle','engine_rev_sweep',x,False,-5,'rev_transient','Throttle rise and release, single non-looping pass',-6,(2,65))
for surface in ['dry','wet']:
    for speed in ['slow','fast']:
        d=6;t=t_for(d);n=len(t);fast=speed=='fast';wet=surface=='wet'
        x=.45*band(n,65,360,True)+(.34 if fast else .22)*band(n,250,1700,True)+(.43 if wet else .12)*band(n,1200,7800,True)
        x*=1+.06*np.sin(2*np.pi*(17 if fast else 9)*t/d)+.08*np.sin(2*np.pi*3*t/d)
        emit('vehicle',f'tire_{surface}_{speed}',x,True,-8 if fast else -12,'tire_'+surface,f'{surface.title()} tire tread and road texture, {speed} speed',-9,(1,45),{'surface_suggestion':surface+'_asphalt','speed_mps_suggestion':20 if fast else 5})
for action in ['open','close']:
    for v in range(1,4):
        t=t_for(.52 if action=='open' else .38);x=np.zeros(len(t)); dt=t_for(.12);f=rng.uniform(450,630)
        click=(.45*band(len(dt),550,6400)+.22*tone(dt,f,.018))*env(dt,.0008,.014)
        add_at(x,click,round(.012*SR));
        if action=='open':
            q=t_for(.34); z=(.20*band(len(q),100,1700)+.13*tone(q,rng.uniform(155,210),.12))*np.sin(np.pi*q/q[-1])**2;add_at(x,z,round(.07*SR));add_at(x,click*.6,round(.37*SR))
        else:
            q=t_for(.25);z=(.8*tone(q,rng.uniform(80,115),.055)+.42*tone(q,rng.uniform(175,245),.035)+.48*band(len(q),85,1100)+.18*band(len(q),1100,4900))*env(q,.0015,.046);add_at(x,z,round((.035+rng.uniform(0,.016))*SR));add_at(x,click*.35,round(.092*SR))
        emit('vehicle',f'door_{action}_{v:02}',x,False,-7 if action=='close' else -11,'door_'+action,f'Car door {action}, distinct latch/body resonance variant {v}',-5,(1,28))
# C: separate heel/toe, material response, each independent seed draw.
for surface in ['dry_asphalt','wet_asphalt','concrete','grass','interior']:
    for v in range(1,5):
        t=t_for(.31 if surface=='wet_asphalt' else .27);n=len(t);x=np.zeros(n);q=t_for(.19);f=rng.uniform(75,125)
        material={'dry_asphalt':(200,3500,.43,.026),'wet_asphalt':(450,8500,.55,.045),'concrete':(300,5200,.37,.022),'grass':(350,6800,.35,.052),'interior':(100,2000,.22,.033)}[surface]
        lo,hi,mix,decay=material
        heel=(.44*tone(q,f,.035)+.31*band(len(q),45,380)+mix*band(len(q),lo,hi))*env(q,.0025,decay)
        add_at(x,heel,round(.008*SR)); q=t_for(.14);toe=(.22*band(len(q),70,480)+mix*.7*band(len(q),lo,hi))*env(q,.004,decay*.8)
        add_at(x,toe,round(rng.uniform(.067,.108)*SR))
        if surface=='wet_asphalt':
            q=t_for(.14);add_at(x,.27*band(len(q),1800,11500)*env(q,.006,.038),round(.043*SR))
        if surface=='grass':
            q=t_for(.16);add_at(x,.23*band(len(q),1200,9200)*env(q,.008,.052),round(.045*SR))
        emit('footsteps',f'{surface}_{v:02}',x,False,float(rng.uniform(-12,-7)),surface,f'{surface.replace("_"," ").title()} shoe heel/toe variation {v}',-6,(1,18),{'surface_suggestion':surface})
# D: original non-recorded emergency oscillator design; smooth repeating pitch contours.
for name,d,cycles in [('siren_wail',8,2),('siren_yelp',4,8)]:
    t=t_for(d);f0,fdev=(760,290) if cycles==2 else (910,310);mod=2*np.pi*cycles*t/d
    ph=2*np.pi*f0*t+fdev*d/cycles*np.sin(mod)
    x=np.sin(ph)+.28*np.sin(2*ph+.3)+.14*np.sin(3*ph+.4)+.055*np.sin(5*ph)
    x*=.84+.16*np.cos(mod-.35);x=np.tanh(.85*x)
    emit('emergency',name,x,True,-5,name,'Original stylized emergency pitch contour, not a copied or jurisdiction-authentic recording',-9,(3,120))
# E: cartoon physical impacts, body thuds, dodge swishes; no gore.
for typ in ['impact','body_fall','dodge_cloth']:
    for v in range(1,4):
        t=t_for({'impact':.28,'body_fall':.55,'dodge_cloth':.34}[typ]);n=len(t)
        if typ=='impact':
            x=(.65*tone(t,rng.uniform(90,150),.044)+.25*tone(t,rng.uniform(220,320),.024)+.6*band(n,95,1600)+.32*band(n,1100,5500))*env(t,.0018,.046)
        elif typ=='body_fall':
            x=(.75*tone(t,rng.uniform(48,77),.08)+.30*band(n,45,480)+.40*band(n,220,2000))*env(t,.004,.071);q=t_for(.22);add_at(x,.38*band(len(q),150,3500)*env(q,.006,.045),round(rng.uniform(.08,.13)*SR))
        else:
            e=np.sin(np.pi*t/t[-1])**2; x=(.63*band(n,300,4200)+.25*band(n,1700,9000))*(e**1.6); x*=.78+.22*np.sin(2*np.pi*rng.uniform(12,19)*t)
        emit('combat',f'{typ}_{v:02}',x,False,float(rng.uniform(-11,-5)),typ,f'Stylized non-gory {typ.replace("_"," ")} variant {v}',-6,(1,28))
# F: local texture inspired by waterfront/transit, explicitly not sampled Vancouver recordings.
d=24;t=t_for(d);n=len(t);mod=.76+.13*np.sin(2*np.pi*3*t/d)+.07*np.sin(2*np.pi*7*t/d)
x=stereo(mod*(.58*band(n,35,250,True)+.18*band(n,220,800,True)+.12*tone(t,92)+.045*tone(t,184)),.09*band(n,160,1500,True))
emit('vancouver','transit_rumble',x,True,-11,'transit_bed','Distant rail/electric traction rumble with soft wheel and machinery texture',-8,None)
d=24;t=t_for(d);n=len(t);x=stereo(.45*band(n,40,180,True)+.14*tone(t,54)+.16*band(n,150,850,True),.14*band(n,100,1400,True))
for i in range(7):
    q=t_for(.35);z=(.2*tone(q,rng.uniform(180,260),.09)+.18*band(len(q),300,2100))*env(q,.018,.09);add_at(x,z,int(rng.integers(n)),rng.uniform(-1,1),True)
emit('vancouver','harbour_industrial',x,True,-12,'harbour_texture','Distant marine machinery and sparse metallic dock texture; no real horn recording',-10,None)
d=24;t=t_for(d);n=len(t);x=stereo(.23*band(n,75,950,True)+.16*band(n,350,2500,True),.12*band(n,200,2300,True))
for _ in range(35):
    q=t_for(.2);z=(.25*band(len(q),100,1000)+.12*band(len(q),600,3500))*env(q,.006,.036);add_at(x,z,int(rng.integers(n)),rng.uniform(-.95,.95),True)
emit('vancouver','crossing_ambience',x,True,-13,'crossing_bed','Diffuse street-corner footsteps and road wash; no authentic accessible crossing signal imitation',-8,None)
# G: restrained tactile interface feedback (not copied phone brand cues).
for typ in ['tap','notification','interaction']:
    for v in range(1,4):
        t=t_for({'tap':.10,'notification':.42,'interaction':.20}[typ]);n=len(t);f=rng.uniform(430,540)
        if typ=='tap': x=(.48*band(n,550,5000)+.45*tone(t,f*1.8,.018))*env(t,.001,.018)
        elif typ=='notification':
            x=(tone(t,f,.12)+.24*tone(t,2.01*f,.07))*env(t,.009,.13);q=t_for(.27);add_at(x,.8*(tone(q,f*1.48,.085)+.16*tone(q,f*2.9,.04))*env(q,.008,.11),round(.10*SR))
        else: x=(.55*tone(t,f*.72,.045)+.20*tone(t,f*1.44,.035)+.34*band(n,350,2600))*env(t,.003,.045)
        emit('ui',f'{typ}_{v:02}',x,False,-12,typ,f'Original restrained phone/UI {typ} feedback variant {v}',-8,None,{'playback':'nonspatial mono'})
# manifest and QA
for bank,items in records.items():
    p=BASE/bank/'manifest.json';p.write_text(json.dumps({'request_id':'AUDIO-001'+BANKS[bank],'version':'0.3','contract_version':'0.3','status':'delivered_candidates','loop_end_convention':'exclusive sample frame index; proposed interpretation, lead confirmation pending','assets':items},indent=2)+'\n')
qa={'method':'Read back PCM WAV, check sample and estimated 4x true peaks, clipped samples, endpoint delta vs interior P99 derivative for loops, first/last sample near digital zero for one-shots. Loop RMS delta is diagnostic only. No subjective listening performed.','thresholds':{'sample_peak_dbfs_max':-1,'estimated_true_peak_dbtp_max':-1,'loop_boundary_step_over_p99_max':1.5,'oneshot_endpoint_dbfs_max':-90},'total':len(measurements),'passed':sum(i['objective_pass'] for i in measurements),'assets':measurements}
(BASE/'AUDIO-001_validation.json').write_text(json.dumps(qa,indent=2)+'\n')
print('TOTAL',qa['total'],qa['passed'])
