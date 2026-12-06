"""ENGINE-013 targeted carry-forward graphical regression; ordinary keyboard only, no state injection."""
from pathlib import Path
import os,subprocess,time,re,math,json,sys
from PIL import ImageGrab
import threading
root=Path(sys.argv[3]).resolve()
root.mkdir(parents=True,exist_ok=True)
log=root/"controls.log"; exe=Path(sys.argv[1]); project=Path(sys.argv[2])
f=log.open("w")
engine_args=[str(exe)]+([] if sys.argv[2]=="-" else ["--path",str(project)])
p=subprocess.Popen(engine_args+["--resolution","960x540","--position","0,0","--max-fps","60","--audio-driver","Dummy","--","--feel-trace"],stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE="1"))
results={}
capture_log=(root/"capture.log").open("w")
recorder=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","warning","-f","x11grab","-framerate","24","-video_size","960x540","-i",os.environ["DISPLAY"],"-c:v","libx264","-preset","ultrafast","-crf","25","-threads","2","-pix_fmt","yuv420p","-y",str(root/"gameplay.mp4")],stdout=capture_log,stderr=subprocess.STDOUT)
def read():return log.read_text(errors="replace")
def key(*a):subprocess.run(["xdotool",*a],check=True,stdout=subprocess.DEVNULL)
def wait_for(fn,timeout=30):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if p.poll() is not None:raise RuntimeError("game exited "+str(p.returncode))
  v=fn()
  if v:return v
  time.sleep(.025)
 raise RuntimeError("timeout")
def rows(tag):
 return [l for l in read().splitlines() if l.startswith(tag)]
def tick():
 rr=re.findall(r"FEEL_(?:DRIVE|WALK) tick=(\d+)",read())
 return int(rr[-1]) if rr else 0
def hold(keys,ticks):
 t=tick()
 try:
  for k in keys:key("keydown",k)
  wait_for(lambda:tick()>=t+ticks)
 finally:
  for k in keys:key("keyup",k)
def tap(k):key("keydown",k);time.sleep(.07);key("keyup",k)
def wait_ticks(n):
 t=tick();wait_for(lambda:tick()>=t+n)
def report(k,v):
 results[k]=bool(v);print("FEEL_TEST",k,bool(v),flush=True)
def drive_row():
 l=rows("FEEL_DRIVE")[-1]
 xyz=tuple(map(float,re.search(r"pos=\(([^)]+)\)",l).group(1).split(",")))
 def val(k):return float(re.search(k+r"=(-?[\d.eE+\-]+)",l).group(1))
 return dict(pos=xyz,yaw=val("yaw"),speed=val("speed"),hp=val("hp"))
def walk_row():
 l=rows("FEEL_WALK")[-1]
 return tuple(map(float,re.search(r"pos=\(([^)]+)\)",l).group(1).split(",")))
def dist(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
def ang(a,b):return abs(math.atan2(math.sin(a-b),math.cos(a-b)))
def shot(name):
 try:ImageGrab.grab().save(root/(name+".png"))
 except Exception as e:print("SCREENSHOT",e)
def reset():
 tap("t");wait_ticks(60)
def set_view(side):
 names=["chase","front","left","rear","right"]
 target=names.index(side)
 for attempt in range(6):
  current=int(re.search(r"index=(\d+)",rows("RY05_INSPECT_VIEW")[-1])[1])
  if current==target:return
  baseline=len(rows("RY05_INSPECT_VIEW"))
  key("keydown","x")
  try:wait_for(lambda:len(rows("RY05_INSPECT_VIEW"))>baseline,timeout=3)
  finally:key("keyup","x")
  wait_ticks(6)
 raise RuntimeError("inspection view not acknowledged "+side)
def inspection_ok(side,baseline):
 records=[l for l in rows("RY05_INSPECT ")[baseline:] if "side="+side+" " in l]
 return bool(records and "visible=6 total=6" in records[-1] and "side="+side+" " in rows("RY05_INSPECT_VIEW")[-1])
def enter():
 hold(["a"],90);hold(["s"],42);wait_ticks(18)
 before=len(rows("FEEL_ENTER"))
 tap("e");wait_for(lambda:len(rows("FEEL_ENTER"))>before)
 wait_ticks(30)
# Ordinary key steering based on observed pose, not runtime state mutation.
def drive_toward(button,x,z,max_ticks,stop_on_impact=False):
 start=tick(); n=len(rows("RY06_CRUSH ")); sign=1 if button=="w" else -1
 key("keydown",button)
 steer=None
 try:
  while tick()-start<max_ticks:
   q=drive_row()
   if stop_on_impact and len(rows("RY06_CRUSH "))>n:return True
   if any("failed=true" in l for l in rows("RY06_FORCE ")[-2:]):return False
   px,_,pz=q["pos"]
   if not stop_on_impact and ((sign==1 and pz>=z) or (sign==-1 and pz<=z)):return True
   desired=math.atan2(sign*(x-px),sign*(z-pz))
   error=math.atan2(math.sin(desired-q["yaw"]),math.cos(desired-q["yaw"]))
   want=("a" if error*sign>0 else "d") if abs(error)>.065 and abs(q["speed"])>.35 else None
   if want!=steer:
    if steer:key("keyup",steer)
    if want:key("keydown",want)
    steer=want
   wait_ticks(6)
 finally:
  if steer:key("keyup",steer)
  key("keyup",button)
 return False

def engage():
 reset()
 tap("f");wait_ticks(6)
 hold(["w"],41);wait_ticks(15)
def launch_key(k,shift=False,walk=False):
 start=len(rows("RY06_COMMIT "))
 if shift:key("keydown","Shift_L")
 if walk:key("keydown","w")
 try:
  tap(k)
  line=wait_for(lambda:rows("RY06_COMMIT ")[-1] if len(rows("RY06_COMMIT "))>start else None,timeout=5)
  return int(re.search(r"tick=(\d+)",line)[1])
 finally:
  if shift:key("keyup","Shift_L")
  if walk:key("keyup","w")
def phase_input(button,started,delay=8):
 if tick()<started+delay:wait_for(lambda:tick()>=started+delay,timeout=5)
 n=len(rows("RY06_COMMIT "))
 tap(button)
 return int(re.search(r"tick=(\d+)",wait_for(lambda:rows("RY06_COMMIT ")[-1] if len(rows("RY06_COMMIT "))>n else None,timeout=5))[1])
def ordinary_chain(sequence):
 for attempt in range(3):
  engage()
  if attempt:hold(["w"],4*attempt);wait_ticks(12)
  n=len(rows("RY04_COMBO ")); parries=len(rows("RY04_PARRY_SUCCESS"))
  try:
   t=launch_key(sequence[0])
   for button in sequence[1:]:t=phase_input(button,t)
   wait_ticks(65)
  except RuntimeError:
   continue
  target=["light","light","heavy"] if sequence==["j","j","k"] else ["light","kick"]
  for line in rows("RY04_COMBO ")[n:]:
   match=re.search(r"sequence=(\[.*?\])",line)
   if match and json.loads(match[1])==target and len(rows("RY04_PARRY_SUCCESS"))==parries:
    shot("combo_"+"".join(sequence));return True
 return False
def num(line,k):return float(re.search(k+r"=(-?[\d.eE+\-]+)",line)[1])
def vec(line,k):return tuple(map(float,re.search(k+r"=\(([^)]+)\)",line)[1].split(",")))
def approach_brace(max_ticks=20):
 l=rows("FEEL_WALK ")[-1];a=vec(l,"pos");b=vec(l,"brace")
 dx=b[0]-a[0];dz=b[2]-a[2];d=math.hypot(dx,dz)
 if d>1.02:
  button=("a" if dx>0 else "d") if abs(dx)>abs(dz) else ("w" if dz>0 else "s")
  hold([button],min(max_ticks,max(6,int((d-.88)*18))))
  wait_ticks(6)
def fresh_parry():
 engage();tap("j");wait_ticks(22)
 return parry_in_place()
def parry_in_place():
 n=len(rows("RY04_PARRY_SUCCESS"));base=len(rows("RY03_AI"))
 for attempt in range(6):
  def cue():
   for l in rows("RY03_AI")[base:]:
    m=re.search(r"actor=(\S+).*contact_at=(\d+)",l)
    if m and int(m[2])>tick()+4:return m[1],int(m[2])
  try:actor,at=wait_for(cue,timeout=7)
  except RuntimeError:return None
  if tick()<at-8:wait_for(lambda:tick()>=at-8)
  hold(["b"],14)
  if len(rows("RY04_PARRY_SUCCESS"))>n:return actor
 return None
def exitcar():
 n=len(rows("RY02_EXIT"));tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>n);wait_ticks(30)
def click(x,y):
 key("mousemove",str(x),str(y));key("click","1");wait_ticks(18)
def actor_row(actor):
 records=[l for l in rows("RY04_ACTOR ") if "actor="+actor+" " in l]
 return records[-1] if records else None
def walk_to(point,stop=.85,limit=170):
 # Navigation uses only observed positions and ordinary WASD.
 start=tick();direction=None
 try:
  while tick()-start<limit:
   target=point() if callable(point) else point
   if target is None:return False
   player=walk_row();dx=target[0]-player[0];dz=target[2]-player[2]
   if math.hypot(dx,dz)<=stop:return True
   wanted=("a" if dx>0 else "d") if abs(dx)>abs(dz) else ("w" if dz>0 else "s")
   if direction!=wanted:
    if direction:key("keyup",direction)
    key("keydown",wanted);direction=wanted
   wait_ticks(3)
 finally:
  if direction:key("keyup",direction)
 return False
def actor_position(actor):
 l=actor_row(actor)
 return vec(l,"pos") if l else None
def late_crush(lines):
 # A new, separated solver episode must begin AFTER terminal failure.
 # The failure-triggering impact itself and persistent contact never count.
 latch=None;pending=False
 for l in lines:
  if l.startswith("RY06_CRUSH "):
   if int(num(l,"serial"))==1:latch=None
   pending=(latch is not None and "failed_before=true" in l and
            num(l,"tick")>latch and num(l,"after")>num(l,"before"))
  elif l.startswith("RY06_PROPULSION_FAILED "):
   latch=int(num(l,"tick"));pending=False
  elif l.startswith("RY03_IMPACT "):
   if pending and num(l,"episode_start")>latch and num(l,"dv")>=.22 and num(l,"approach_normal")>=1.25:
    print("LATE_CONTACT_PROOF",l,flush=True);return True
   pending=False
 return False
def injury_pair(lines,contacts):
 # Same NPC, same pursuit state and comparable observed distance; measure
 # actual position delta, not a requested speed or an injury animation.
 # Require an actual leg contact between the healthy and injured samples.
 paired=[]
 healthy=[l for l in lines if "actor=toybox.brace " in l and "state=APPROACH " in l and num(l,"mobility")>=.99 and num(l,"recoil_mps")<=.03 and num(l,"motor_mps")>=2.85 and num(l,"actual_mps")>=2.65]
 injured=[l for l in lines if "actor=toybox.brace " in l and "state=APPROACH " in l and num(l,"mobility")<=.64 and num(l,"recoil_mps")<=.03 and num(l,"motor_mps")>=.90*3.1*num(l,"mobility") and num(l,"actual_mps")>0]
 for a in healthy:
  for b in injured:
   if num(b,"tick")<=num(a,"tick") or abs(num(a,"range")-num(b,"range"))>.30:continue
   if not any(num(a,"tick")<t<num(b,"tick") for t in contacts):continue
   if num(b,"actual_mps")<=.78*num(a,"actual_mps"):
    paired.append((a,b))
 if paired:
  print("INJURY_MATCH_HEALTHY",paired[0][0],flush=True)
  print("INJURY_MATCH_INJURED",paired[0][1],flush=True)
 return bool(paired)
def leg_contacts(lines):
 # A real posed contact with the Brace actor precedes its hit classification.
 tick_hit=None;out=[]
 for l in lines:
  if l.startswith("TOYBOX_CONTACT player->"):
   tick_hit=int(num(l,"tick")) if "player->toybox.brace " in l else None
  elif l.startswith("RY03_HIT "):
   if tick_hit is not None and "region=leg_" in l and num(l,"damage")>0:out.append(tick_hit)
   tick_hit=None
 return out
def npc_fairness(lines):
 # Exact SIM005/SIM006 plant, reaction, token and recovery floors.
 plant={"brawler":10,"duelist":8,"heavy":14}
 reaction={"brawler":26,"duelist":16,"heavy":32}
 tokens={"brawler":1,"duelist":2,"heavy":1}
 recovery={"brawler":650,"duelist":650,"heavy":1150}
 passed=set();violations=[];guards=0
 # Reset boundaries matter: NPC acknowledgement counters are per encounter.
 segments=[[]]
 for l in lines:
  if l.startswith("RY03_TARGET "):segments.append([])
  segments[-1].append(l)
 for segment in segments:
  begins=[];ends=[];proof=[];cues={};contact=set();high={}
  for l in segment:
   if l.startswith("RY03_AI "):
    actor=re.search(r"actor=(\S+)",l)[1];tier=re.search(r"tier=(\S+)",l)[1]
    if tier not in plant:violations.append(l);continue
    when=int(num(l,"tick"))
    if " decision=guard " in l:
     guards+=1;cue=int(num(l,"cue"));ready=cues.get((actor,cue))
     if ready is None or when<ready[1] or ready[1]-ready[0]<reaction[tier] or num(l,"tokens")>tokens[tier]:violations.append(l)
    elif "contact_at=" in l:
     begins.append((actor,tier,l))
     delay=num(l,"contact_at")-when
     heavy_kick="decision=high_kick_" in l
     if num(l,"plant_ticks")<plant[tier] or delay<8 or (heavy_kick and delay<18):violations.append(l)
     if heavy_kick:
      if actor in high and when-high[actor]<360:violations.append(l)
      high[actor]=when
   elif l.startswith("RY04_AI_CUE "):
    cues[(re.search(r"actor=(\S+)",l)[1],int(num(l,"serial")))]=(int(num(l,"visible_tick")),int(num(l,"ready_tick")))
   elif l.startswith("RY06_NPC_END "):ends.append(l)
   elif l.startswith("RY06_NPC_PROOF ") and "committed=true" in l:
    proof.append(l)
    if num(l,"motor_mps")>.01 or num(l,"locked_dot")<.99 or num(l,"actual_m")>num(l,"root_m")+num(l,"recoil_mps")/60+.012:violations.append(l)
   elif l.startswith("TOYBOX_CONTACT player->"):contact.add(re.search(r"player->(\S+)",l)[1])
  for actor,tier,l in begins:
   t=int(num(l,"tick"));ack=int(num(l,"ack"))
   complete=[e for e in ends if "actor="+actor+" " in e and int(num(e,"ack"))==ack and t<num(e,"tick")<=t+110]
   if not complete:continue # Interrupted/parried attacks are not completed cycles.
   end=complete[0];end_tick=num(end,"tick")
   floor=recovery[tier]
   if "decision=high_kick_" in l:floor=max(floor,{"brawler":720,"duelist":670,"heavy":1150}[tier])
   subsequent=[q for a,ti,q in begins if a==actor and int(num(q,"ack"))==ack+1 and end_tick<num(q,"tick")]
   if num(end,"recovery_ms")<floor or (subsequent and num(subsequent[0],"tick")-end_tick+1<math.ceil(num(end,"recovery_ms")*.06)):
    violations.append(end);continue
   samples=[p for p in proof if "actor="+actor+" " in p and int(num(p,"ack"))==ack and t<=num(p,"tick")<=end_tick]
   if len(samples)<3 or actor not in contact:continue
   if tier not in passed:print("NPC_COMMIT_PROOF",tier,l,end,"samples",len(samples),flush=True)
   passed.add(tier)
 print("NPC_TIER_COVERAGE",sorted(passed),"observed_guards",guards,"violations",len(violations),flush=True)
 for line in violations[:12]:print("NPC_FAIRNESS_VIOLATION",line,flush=True)
 return passed==set(plant) and guards>0 and not violations
try:
 wait_for(lambda:rows("TOYBOX_READY"))
 window=subprocess.check_output(["xdotool","search","--onlyvisible","--name","STICKMAN"],text=True).splitlines()[-1]
 key("windowfocus",window);wait_ticks(60)
 for trial in range(3):
  reset()
  # This is a parked-seat transaction test, not a pedestrian impact test.
  # The previous timed route crossed the sedan's front corner and caused
  # real 4 HP damage before entry on trial 2. Approach from the open side.
  hold(["a"],70);wait_ticks(18);hold(["s"],26);wait_ticks(18)
  pos=walk_row()
  before=len(rows("FEEL_ENTER"));tap("e");wait_for(lambda:len(rows("FEEL_ENTER"))>before)
  wait_ticks(30);a=drive_row()
  print("PARKED_APPROACH",trial,pos,a,flush=True)
  exitcar()
  n=len(rows("RY02_ENTER"));tap("e");wait_for(lambda:len(rows("RY02_ENTER"))>n);wait_ticks(30)
  b=drive_row();report("parked_cycle_"+str(trial),dist(a["pos"],b["pos"])<.12 and ang(a["yaw"],b["yaw"])<.06 and a["hp"]==100 and b["hp"]==100)
 # Compare weak wall and cargo in an actual driving trial.
 reset();enter()
 if "hard=true" in rows("RY03_TARGET")[-1]:
  tap("c");wait_ticks(60);enter()
 n=len(rows("RY03_BREAKTHROUGH"));p0=len(rows("RY03_PANEL"));c0=len(rows("RY04_CARGO_EDGE"))
 hold(["w"],186);wait_ticks(12)
 report("weak_breakthrough",len(rows("RY03_BREAKTHROUGH"))>n)
 report("weak_panel_movement",len(rows("RY03_PANEL"))-p0>=4)
 hold(["space"],90);wait_ticks(120)
 report("cargo_secondary",any("source=CascadeCrate" in l and re.search(r"target=CascadeCrate",l) for l in rows("RY04_CARGO_EDGE")[c0:]))
 before=len(rows("TOYBOX_CAR_DAMAGE"));exitcar();wait_ticks(120)
 report("weak_exit_stable",len(rows("TOYBOX_CAR_DAMAGE"))==before);shot("weak")
 # Rear and bilateral side damage through ordinary controls, independently reset.
 reset();enter()
 n=len(rows("RY06_CRUSH "));hold(["s"],180);hold(["space"],60)
 report("rear_contact",any("region=rear " in l for l in rows("RY06_CRUSH ")[n:]))
 set_view("rear");wait_ticks(18);shot("rear");set_view("chase")
 # Prior independently reproduced rear route, adapted using actual steering.
 # The same sedan must advance past S2 and detach its trunk, not reset.
 rear_start=n;rear_detach=len(rows("RY06_DETACH "))
 for attempt in range(4):
  if any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):break
  drive_toward("w",7,-4,420);hold(["space"],60)
  drive_toward("s",7,-15.3,480,True);hold(["space"],60)
  if any("component=rear_trunk_lid " in l for l in rows("RY06_DETACH ")[rear_detach:]):break
 rear=[l for l in rows("RY06_CRUSH ")[rear_start:] if "region=rear " in l]
 report("severe_rear_progression",len(rear)>=2 and any(re.search(r"stage=[345] ",l) for l in rear) and any("component=rear_trunk_lid " in l for l in rows("RY06_DETACH ")[rear_detach:]))
 set_view("rear");wait_ticks(18);shot("rear_severe");set_view("chase")
 for region,steer in [("side_L","a"),("side_R","d")]:
  reset();enter();n=len(rows("RY06_CRUSH "))
  hold(["w",steer],126);hold(["w"],40);hold(["space"],60)
  report("contact_"+region,any("region="+region+" " in l for l in rows("RY06_CRUSH ")[n:]))
  n=len(rows("RY06_FORCE "));hold(["s",steer],42);hold(["space"],48)
  report("steering_"+region,any(float(re.search(r"steering=([\d.]+)",l)[1])<.99 and "throttle=-1.0" in l for l in rows("RY06_FORCE ")[n:]))
  set_view("left" if region=="side_L" else "right");wait_ticks(18);shot(region)
 # Repeat actual glancing contacts without reset on one car per trial.
 # Route may miss; never infer a side stage from front or rear impacts.
 doors=False;wheels=False;mixed=False
 for region,steer,edge,turn in [("side_L","a",12,126),("side_R","d",-12,126),("side_L","a",12,123),("side_L","a",12,129)]:
  if turn!=126 and wheels:break
  reset();enter();n=len(rows("RY06_CRUSH "));parts=len(rows("RY06_DETACH "))
  hold(["w",steer],turn);hold(["w"],40);hold(["space"],60)
  misses=0
  for attempt in range(5):
   if any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]) or misses>=2:break
   drive_toward("s",7,-6,480);hold(["space"],60)
   start_side=len(rows("RY06_CRUSH "))
   drive_toward("w",edge,5,420,True);hold(["space"],60)
   misses=0 if any("region="+region+" " in l for l in rows("RY06_CRUSH ")[start_side:]) else misses+1
   side="L" if region=="side_L" else "R"
   if any("component=wheel_" in l and "_"+side+" " in l for l in rows("RY06_DETACH ")[parts:]):break
  actual=rows("RY06_CRUSH ")[n:]
  side="L" if region=="side_L" else "R"
  detach=rows("RY06_DETACH ")[parts:]
  doors=doors or (any("region="+region+" " in l and re.search(r"stage=[345] ",l) for l in actual) and any("component=door_" in l and "_"+side+" " in l for l in detach))
  # Require the actual matching component detach and same-car force evidence.
  wheel_ok=any("component=wheel_" in l and "_"+side+" " in l for l in detach) and any("missing_wheels=" in l and not "missing_wheels=0 " in l for l in rows("RY06_FORCE ")[-25:])
  wheels=wheels or wheel_ok
  print("WHEEL_ROUTE",region,turn,"detach",wheel_ok,"crush",actual,flush=True)
  if not any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):
   drive_toward("s",7,-15.3,540,True);hold(["space"],60)
   if not any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):
    drive_toward("w",7,9,540,True);hold(["space"],60)
  # Let a terminal wreck coast without more throttle/braking; count only
  # a real later separated collision, never the failure-triggering impact.
  if any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):wait_ticks(90)
  actual=rows("RY06_CRUSH ")[n:]
  touched={re.search(r"region=(\S+)",l)[1] for l in actual}
  mixed=mixed or ({"front","rear"}.issubset(touched) and bool(touched&{"side_L","side_R"}))
  set_view("left" if region=="side_L" else "right");wait_ticks(18);shot("severe_"+region)
 # Keep mixed-region validation separate from the severe side destruction
 # trial: deliberately destroying a side first can consume the HP budget.
 # A fresh sedan must still demonstrate all three actual regions without
 # resetting between the contacts. No impact or state injection.
 if not mixed:
  for steer in ("d","a"):
   reset();enter();n=len(rows("RY06_CRUSH "))
   hold(["w",steer],126);hold(["w"],40);hold(["space"],60)
   for direction,x,z in [("s",7,-15.3),("w",7,9)]:
    if any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):break
    drive_toward(direction,x,z,540,True)
    if any("failed_after=true" in l for l in rows("RY06_CRUSH ")[n:]):
     wait_ticks(90) # genuine post-cutout coast, no forced brake/velocity
     break
    hold(["space"],60)
   touched={re.search(r"region=(\S+)",l)[1] for l in rows("RY06_CRUSH ")[n:]}
   mixed={"front","rear"}.issubset(touched) and bool(touched&{"side_L","side_R"})
   print("MIXED_ROUTE",steer,sorted(touched),"passed",mixed,flush=True)
   if mixed:shot("mixed_regions");break
 report("severe_side_door_detach",doors)
 report("damaged_wheel_detach",wheels)
 report("mixed_region_same_vehicle",mixed)
 # Late separated contact is now measured on the exact terminal front wreck in the main suite.
 # Actual bowling, with the independent QA05 D90/W10 approach as baseline.
 # Adjust x by ordinary movement only, avoid pushing the ball before striking.
 bowled=False
 for trial in range(3):
  reset();n=len(rows("YARD_LAUNCH "));c=len(rows("YARD_CHAIN_END "))
  hold(["d"],90+(trial-1)*3);hold(["w"],10);wait_ticks(12)
  tap("k");wait_ticks(420)
  end=rows("YARD_CHAIN_END ")[c:]
  if len(rows("YARD_LAUNCH "))>n and any("pins=10" in l for l in end):
   bowled=True;shot("bowling");break
 report("bowling_chain",bowled)
 # Distinguish genuine free-space root movement from correct collision clipping.
 # CI47492039883: commit at10573, still active through10608, reset10614
 # before the completion record could be observed. Await the actual matching
 # completion rather than an elapsed guess that includes braking and planting.
 def completed_step_heavy(label):
  offset=log.stat().st_size
  def step_trace():
   with log.open("rb") as evidence:
    evidence.seek(offset)
    return evidence.read().decode(errors="replace").splitlines()
  key("keydown","w")
  try:
   wait_ticks(9)
   tap("k")
   commit=wait_for(lambda:next((l for l in step_trace() if l.startswith("RY06_COMMIT ") and "clip=step_heavy_" in l),None),timeout=5)
   clip=re.search(r"clip=(\S+)",commit)[1]
   committed_tick=num(commit,"tick")
   done=wait_for(lambda:next((l for l in step_trace() if l.startswith("RY06_ROOT_END ") and "clip="+clip+" " in l and num(l,"tick")>committed_tick),None),timeout=5)
   print("STEP_ROOT_PROOF",label,commit,done,flush=True)
   return done
  except RuntimeError as e:
   print("STEP_ROOT_PROOF",label,"missing completion",str(e),flush=True)
   return None
  finally:key("keyup","w")
 reset()
 step=completed_step_heavy("free")
 report("step_heavy_bounded_root",bool(step and .10<=math.hypot(vec(step,"actual_root_m")[0],vec(step,"actual_root_m")[2])<=.18));shot("step_heavy")
 engage()
 step=completed_step_heavy("blocked")
 report("step_heavy_collision_clipped",bool(step and math.hypot(vec(step,"actual_root_m")[0],vec(step,"actual_root_m")[2])<.025 and math.hypot(vec(step,"requested_root_m")[0],vec(step,"requested_root_m")[2])>=.10))
 # Normal held-forward step-heavy, then pursue through recovery.
 # CI47490953131: 19/21 trials never requested a follow-up. In most
 # failed trials the player stayed at z=-1.20 after root end while the
 # ragdoll receded to range >2m. Both successful trials physically moved.
 # Avoid a same-frame W-up/W-down transition: maintain one continuous
 # movement key across the committed strike and its normal recovery.
 # The runtime still forbids voluntary translation during commitment.
 variants={"grounded_kick_L","grounded_strike_L","grounded_kick","grounded_strike"}
 found=set()
 for i in range(24):
  wanted_variant=("grounded_kick_L","grounded_strike_L","grounded_kick","grounded_strike")[i%4]
  if wanted_variant in found:continue
  reset()
  if i%4>=2:tap("j");wait_ticks(45) # alternate limb via real whiff
  approach_ticks=(41,43,45,41,43,45)[i//4]
  tap("f");wait_ticks(6);hold(["w"],approach_ticks);wait_ticks(15)
  # Read only the current trial's appended trace, not the multi-MB log
  # repeatedly during a short input window. All observations are public
  # gameplay traces; control is exclusively ordinary keyboard input.
  segment_offset=log.stat().st_size
  def trial_lines():
   with log.open("rb") as evidence:
    evidence.seek(segment_offset)
    return evidence.read().decode(errors="replace").splitlines()
  def trial_tick():
   frames=[l for l in trial_lines() if l.startswith("FEEL_WALK ")]
   return int(num(frames[-1],"tick")) if frames else 0
  direction="w";requested=False;request_tick=None;last_range=None
  request_range=(1.46,1.52,1.42,1.46,1.35,1.26)[i//4]
  button="l" if i%2==0 else "k"
  samples=[]
  key("keydown",direction)
  try:
   wait_ticks(9)
   tap("k")
   try:
    wait_for(lambda:any(l.startswith("FEEL_FALL ") and "id=toybox.brace " in l for l in trial_lines()),timeout=3)
    root_end=wait_for(lambda:next((l for l in trial_lines() if l.startswith("RY06_ROOT_END ") and "clip=step_heavy_" in l),None),timeout=3)
   except RuntimeError:
    print("GROUND_TRIAL",i,wanted_variant,"no completed step knockdown",flush=True)
    continue
   start=int(num(root_end,"tick"))
   # W is still held. The game controls braking, authored root and
   # cooldown; there is no new key transition at the recovery boundary.
   while trial_tick()-start<48:
    segment=trial_lines()
    live=[l for l in segment if l.startswith("RY06_LIVE_GROUND ") and "target=toybox.brace " in l]
    frames=[l for l in segment if l.startswith("FEEL_WALK ")]
    if not live or not frames:break
    l=live[-1];frame=frames[-1];frame_tick=int(num(frame,"tick"))
    if frame_tick-int(num(l,"tick"))>12:break
    remaining=num(l,"remaining_s")
    target=vec(l,"pos");player=vec(frame,"pos")
    dx=target[0]-player[0];dz=target[2]-player[2]
    d=math.hypot(dx,dz)
    closing=last_range is not None and d<last_range-.015
    last_range=d
    samples.append((frame_tick,round(player[0],3),round(player[2],3),round(d,3),round(remaining,3),round(target[1],3),direction))
    if remaining<.56:break
    if target[1]<=.48 and d<=request_range and (closing or d<1.12):
     request_tick=frame_tick
     print("GROUND_REQUEST",button,"trial",i,"wanted",wanted_variant,"tick",request_tick,"range",d,"remaining",remaining,"height",target[1],flush=True)
     nbuf=sum(q.startswith("RY04_BUFFER ") for q in segment)
     key("keydown",button)
     try:
      wait_for(lambda:sum(q.startswith("RY04_BUFFER ") for q in trial_lines())>nbuf,timeout=2)
      requested=True
     except RuntimeError:
      print("GROUND_TRIAL",i,wanted_variant,"input not acknowledged",flush=True)
     finally:key("keyup",button)
     break
    # Correct only material off-axis drift; keep forward held for the
    # normal near-straight knockdown. Avoid twitching on proxy changes.
    wanted=("a" if dx>0 else "d") if abs(dx)>max(.35,abs(dz)) else ("w" if dz>0 else "s")
    if wanted!=direction:
     key("keyup",direction)
     direction=wanted
     key("keydown",direction)
    wait_for(lambda:trial_tick()>=frame_tick+3,timeout=3)
  finally:key("keyup",direction)
  print("GROUND_APPROACH",i,wanted_variant,"samples(tick,x,z,range,down_s,height,key)",samples,flush=True)
  if not requested:
   print("GROUND_TRIAL",i,wanted_variant,"no timely close approach",flush=True)
   continue
  wait_for(lambda:trial_tick()>=request_tick+64,timeout=5)
  # Exact same-trial focused selection, matching committed clip and
  # actual Brace ragdoll contact. Neither a standing hit nor a whiff counts.
  segment=trial_lines()
  selects=[l for l in segment if l.startswith("RY05_GROUNDED_SELECT ") and "actor=toybox.brace " in l and "focus=true" in l and num(l,"tick")>=request_tick]
  commits=[l for l in segment if l.startswith("RY06_COMMIT ") and num(l,"tick")>=request_tick]
  proof=None
  for j,line in enumerate(segment):
   m=re.search(r"^RY03_HIT .*grounded=true.*clip=(\S+)",line)
   if not m or m[1] not in variants or j==0:continue
   contact=segment[j-1]
   if not contact.startswith("TOYBOX_CONTACT player->toybox.brace "):continue
   hit_tick=num(contact,"tick")
   matching=[q for q in commits if "kind=grounded " in q and "clip="+m[1]+" " in q and num(q,"tick")<=hit_tick]
   if matching and any(num(q,"tick")==num(matching[-1],"tick") for q in selects):
    found.add(m[1]);proof=m[1];shot("focus_"+m[1])
  print("GROUND_TRIAL",i,wanted_variant,"actual",proof,"commits",commits,"selects",selects,flush=True)
  if found==variants:break
 for v in sorted(variants):report("focus_"+v,v in found)
 reset();n=len(rows("RY04_PARRY_SUCCESS"));expiry=len(rows("RY04_PARRY_EXPIRED"));tap("b");wait_ticks(30)
 report("empty_parry_expires",len(rows("RY04_PARRY_SUCCESS"))==n and len(rows("RY04_PARRY_EXPIRED"))>expiry)
 n=len(rows("RY04_COUNTER "));actor=fresh_parry();report("actual_parry",bool(actor))
 if actor:approach_brace(12);tap("j");wait_ticks(45)
 report("same_target_counter",bool(actor and any("target="+actor+" " in l for l in rows("RY04_COUNTER ")[n:])))
 reset();hold(["a"],15);n=len(rows("RY03_EVADE"));tap("q");wait_ticks(32)
 report("evade",len(rows("RY03_EVADE"))>n)
 # Matched leg-injury trial. Prior attempts were interrupted by NPC light
 # startup before the kick's active frame. Earn a real parry opening,
 # then perform a low kick; never modify the target or protection timers.
 matched=False
 for attempt in range(4):
  engage();offset=len(read().splitlines())
  tap("j");wait_ticks(30);hold(["s"],46);wait_ticks(12)
  for k in range(3):
   actor=parry_in_place()
   if actor!="toybox.brace":break
   # Real focus is already enabled. Close only if outside kick reach.
   approach_brace(8)
   tap("l");wait_ticks(40)
   segment=read().splitlines()[offset:]
   print("INJURY_TRIAL",attempt,k,"leg_contacts",leg_contacts(segment),flush=True)
   # Retreat sufficiently far for sustained pursuit, then stop in clear space.
   hold(["Shift_L","s"],32+(attempt%2)*8);wait_ticks(30)
   segment=read().splitlines()[offset:]
   matched=injury_pair([l for l in segment if l.startswith("RY06_NPC_PROOF ")],leg_contacts(segment))
   if matched or num(rows("FEEL_WALK ")[-1],"brace_hp")<=0 or num(rows("FEEL_WALK ")[-1],"hp")<=0:break
  if matched:shot("injury_comparison");break
 report("functional_injury_contrast",matched)
 # Explicit complete cycle for every tier, independent of the injury trial.
 # A successful parry interrupts the brawler, so it cannot count as a
 # completed windup/recovery cycle. Never enable aggression by injection.
 for target,side in [("toybox.brace",None),("toybox.rebound","d"),("toybox.rare_showboat","a")]:
  if side is None:
   engage()
  else:
   reset()
   # Detour around Brace, then close on the observed live actor position.
   hold([side],43);wait_ticks(10)
   if not walk_to(lambda:actor_position(target),.75,180):continue
   tap("f");wait_ticks(6)
  for attack in range(3):
   tap("j" if attack!=1 else "l");wait_ticks(45)
   if any("player->"+target+" " in l for l in rows("TOYBOX_CONTACT player->")[-3:]):break
   walk_to(lambda:actor_position(target),.73,45)
  # Observe actual windup/commit/recovery and permit ordinary follow-up.
  wait_ticks(100);tap("q");wait_ticks(45);walk_to(lambda:actor_position(target),.78,65)
  tap("j");wait_ticks(100);shot("npc_"+target.split(".")[-1])
 # Earn progression with ordinary attacks and pickups, no injected balance.
 engage()
 for attempt in range(18):
  line=rows("FEEL_WALK ")[-1]
  if num(line,"brace_hp")<=0 or num(line,"hp")<=0:break
  approach_brace()
  tap("k" if attempt%4==0 else "l" if attempt%4==1 else "j");wait_ticks(58)
  if num(rows("FEEL_WALK ")[-1],"brace_hp")<=0:break
 report("earned_defeat",num(rows("FEEL_WALK ")[-1],"brace_hp")<=0)
 for _ in range(4):tap("e");wait_ticks(12);approach_brace(12)
 tap("i");wait_ticks(20);shot("shop")
 # Same purchase buttons documented by independent QA on prior HUD.
 click(220,264);click(220,340);shot("purchase");tap("i");wait_ticks(36)
 report("earned_paddle_purchase",any("id=gp.tool.puff " in l and "new=true" in l and "spent=95" in l and "cash=0" in l and "equipped=true" in l for l in rows("RY06_PURCHASE ")))
 reset();tap("f");wait_ticks(6);hold(["w"],41);wait_ticks(15)
 n=len(rows("RY04_PADDLE "));r=len(rows("RY05_RECOVERY "));tap("k");wait_ticks(80)
 report("paddle_contact_after_reset",any("contact=true" in l for l in rows("RY04_PADDLE ")[n:]))
 report("paddle_recovery",any("extra_ms=150" in l for l in rows("RY05_RECOVERY ")[r:]));shot("paddle")
 report("npc_commitment_fairness",npc_fairness(read().splitlines()))
 contacts=rows("TOYBOX_CONTACT player->");hits=rows("RY03_HIT ")
 report("single_contact_authority",bool(contacts) and len(contacts)==len(hits))
except Exception as e:
 print("FEEL_HARNESS_ERROR",repr(e),flush=True);results["harness_completed"]=False
finally:
 try:
  tap("Escape");p.wait(timeout=12)
 except Exception:p.terminate();p.wait(timeout=12);results["graceful_shutdown"]=False
 if recorder.poll() is None:
  recorder.send_signal(2)
  try:recorder.wait(timeout=20)
  except subprocess.TimeoutExpired:recorder.terminate();recorder.wait(timeout=10)
 capture_log.close();f.close();data=read();print(data,flush=True)
 report("no_script_errors",not re.search(r"(?m)^(?:SCRIPT ERROR|ERROR:|Parse Error)",data) and "GDScript backtrace" not in data)
 report("no_shutdown_leak","instances leaked" not in data and "resources still in use" not in data)
 (root/"controls-results.json").write_text(json.dumps(results,indent=2))
 print("FEEL_REGRESSION_RESULT",json.dumps(results),flush=True)
sys.exit(0 if results and all(results.values()) else 1)
