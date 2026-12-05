"""ENGINE-014 targeted damaged handling and injury visibility regression; ordinary keyboard only, no state injection."""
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
# Additive ENGINE-014 targeted tests, using inherited normal-control helpers.
try:
 wait_for(lambda:rows("TOYBOX_READY"))
 window=subprocess.check_output(["xdotool","search","--onlyvisible","--name","STICKMAN"],text=True).splitlines()[-1]
 key("windowfocus",window);wait_ticks(60)
 severe_right=False; three_limp=False; two_limp=False; scrape=False; right_visual=False
 tap("6");wait_ticks(60)
 if not rows("RY07_HANDLING_BAY "):raise RuntimeError("handling layout not acknowledged")
 for turn in (126,123,129):
  reset();enter()
  n=len(rows("RY06_CRUSH "));parts=len(rows("RY06_DETACH "));force=len(rows("RY07_TRACTION "));scr=len(rows("RY07_UNDERBODY_CONTACT "));loop=len(rows("RY07_LOOP "));vis=len(rows("RY07_WRECK_VISUAL "))
  hold(["w","d"],turn);hold(["w"],40);hold(["space"],60)
  misses=0
  for attempt in range(6):
   if any("failed=true" in l for l in rows("RY07_TRACTION ")[-3:]) or misses>=2:break
   if any("component=wheel_" in l and "_R " in l for l in rows("RY06_DETACH ")[parts:]):break
   drive_toward("s",7,-6,480);hold(["space"],60)
   start_side=len(rows("RY06_CRUSH "))
   drive_toward("w",2,5,420,True);hold(["space"],60)
   misses=0 if any("region=side_R " in l for l in rows("RY06_CRUSH ")[start_side:]) else misses+1
  right=any("region=side_R " in l and re.search(r"stage=[45] ",l) for l in rows("RY06_CRUSH ")[n:]) and any("component=wheel_" in l and "_R " in l for l in rows("RY06_DETACH ")[parts:])
  severe_right=severe_right or right
  if right:
   right_visual=right_visual or any("key=wheel_" in l and "_R " in l and "detached=true" in l for l in rows("RY07_WRECK_VISUAL ")[vis:])
   hold(["s"],60);hold(["space"],30);hold(["Shift_L","w"],65);hold(["space"],30)
   # Use the optional visible rear axle fixture on the same car, with
   # no state injection. Reverse away from obstructions before deployment.
   for back in (55,35,35):
    if any("failed=true" in l for l in rows("RY07_TRACTION ")[-3:]):break
    hold(["s"],back);hold(["space"],65)
    ready=len(rows("RY07_REAR_SLED_READY "))
    tap("8");wait_ticks(12)
    if len(rows("RY07_REAR_SLED_READY "))>ready:
     tap("8");wait_ticks(65)
     hold(["Shift_L","w"],60);hold(["space"],30)
     break
   # Retain original normal-driving route if the optional fixture does not yield proof.
   for direction,edge,goal in [("s",2,-1),("w",2,8),("s",2,-4),("w",12,5),("s",12,-4)]:
    if any("supported=2 attached=2 " in l and "failed=false" in l and "boost=false" in l and num(l,"thrust_N")>0 for l in rows("RY07_TRACTION ")[force:]):break
    if any("failed=true" in l for l in rows("RY07_TRACTION ")[-3:]):break
    drive_toward("w" if direction=="s" else "s",7,7 if direction=="s" else -6,480);hold(["space"],30)
    drive_toward(direction,edge,goal,420,True);hold(["space"],30)
    hold(["Shift_L","w"],35);hold(["space"],20)
    if any("supported=2 attached=2 " in l and "failed=false" in l and "boost=false" in l and num(l,"thrust_N")>0 for l in rows("RY07_TRACTION ")[force:]):break
  records=rows("RY07_TRACTION ")[force:]
  three_limp=three_limp or any("supported=3 attached=3 " in l and "failed=false" in l and num(l,"thrust_N")>0 for l in records)
  two_limp=two_limp or any("supported=2 attached=2 " in l and "failed=false" in l and "boost=false" in l and num(l,"thrust_N")>0 for l in records)
  scrape=scrape or (any(num(l,"impulse_Ns")>0 and num(l,"speed")>.55 for l in rows("RY07_UNDERBODY_CONTACT ")[scr:]) and any("cue=wheel_scrape on=true" in l for l in rows("RY07_LOOP ")[loop:]))
  print("RY07_DAMAGED_TRIAL",turn,"right",right,"three",three_limp,"two",two_limp,"scrape",scrape,flush=True)
  if severe_right and three_limp and two_limp and scrape and right_visual:break
 report("right_severe_wheel_detach",severe_right)
 report("right_detached_hub_visual",right_visual)
 report("actual_three_wheel_limp",three_limp)
 report("actual_two_wheel_limp_no_boost",two_limp)
 report("actual_moving_underbody_scrape",scrape)
 shot("damaged_handling")
 # Actual injury through prior ordinary parry/low kick route. Setting is
 # cosmetic only: toggling must preserve the same region's injury points.
 tap("6");wait_ticks(60)
 reset();tap("4");wait_ticks(12)
 mark=False
 for attempt in range(5):
  engage();offset=len(rows("RY07_MARK_VISUAL "))
  tap("j");wait_ticks(30);hold(["s"],46);wait_ticks(12)
  for k in range(4):
   actor=parry_in_place()
   if actor!="toybox.brace":break
   approach_brace(8);tap("l");wait_ticks(40)
   records=[l for l in rows("RY07_MARK_VISUAL ")[offset:] if "actor=toybox.brace " in l and re.search(r"region=(arm|leg)_[LR] ",l) and "new=true legacy=false enabled=true" in l and re.search(r"level=[23] ",l)]
   if records:
    line=records[-1];region=re.search(r"region=(\S+)",line)[1];points=num(line,"points")
    shot("mark_on");n=len(rows("RY07_MARK_VISUAL "));tap("4");wait_ticks(12)
    off=any("actor=toybox.brace region="+region+" " in l and num(l,"points")==points and "new=false legacy=true enabled=false" in l for l in rows("RY07_MARK_VISUAL ")[n:])
    shot("mark_off");n=len(rows("RY07_MARK_VISUAL "));tap("4");wait_ticks(12)
    on=any("actor=toybox.brace region="+region+" " in l and num(l,"points")==points and "new=true legacy=false enabled=true" in l for l in rows("RY07_MARK_VISUAL ")[n:])
    mark=off and on
    break
   hold(["Shift_L","s"],32+(attempt%2)*8);wait_ticks(30)
  if mark:break
 report("optional_mark_real_injury_exclusive_toggle",mark)
 tap("Escape");p.wait(timeout=15)
 report("clean_exit",p.returncode==0)
 report("strict_diagnostics",not re.search(r"(?m)^(?:SCRIPT ERROR|ERROR:|Parse Error)",read()) and "GDScript backtrace" not in read() and "instances leaked" not in read())
except Exception as e:
 print("RY07_EXTRA_EXCEPTION",repr(e),flush=True)
 results["driver_complete"]=False
finally:
 if p.poll() is None:
  p.terminate()
  try:p.wait(timeout=8)
  except subprocess.TimeoutExpired:p.kill();p.wait()
 if recorder.poll() is None:
  recorder.terminate()
  try:recorder.wait(timeout=8)
  except subprocess.TimeoutExpired:recorder.kill();recorder.wait()
 f.close();capture_log.close()
 (root/"controls-results.json").write_text(json.dumps(results,indent=2)+"\n")
 print("RY07_EXTRA_RESULT",json.dumps(results),flush=True)
sys.exit(0 if len(results)==8 and all(results.values()) else 1)
