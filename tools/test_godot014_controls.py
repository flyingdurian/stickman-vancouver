"""ENGINE-014 initial normal-control integration gate; ordinary keyboard only, no state injection."""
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
def power_trial(kind,button,charged=False):
 for attempt in range(4):
  engage()
  if attempt:
   hold(["w"],4*attempt);wait_ticks(12)
  before=len(rows("RY07_POWER_COMMIT "))
  contacts=len(rows("RY07_POWER_CONTACT "))
  ends=len(rows("RY07_POWER_END "))
  try:
   if charged:
    key("keydown","Shift_L")
    try:hold(["k"],32)
    finally:key("keyup","Shift_L")
   else:tap(button)
   commit=wait_for(lambda:rows("RY07_POWER_COMMIT ")[-1] if len(rows("RY07_POWER_COMMIT "))>before else None,timeout=5)
   if "kind="+kind+" " not in commit:continue
   done=wait_for(lambda:rows("RY07_POWER_END ")[-1] if len(rows("RY07_POWER_END "))>ends else None,timeout=7)
   hit=[l for l in rows("RY07_POWER_CONTACT ")[contacts:] if "action="+kind+" " in l]
   print("RY07_POWER_TRIAL",kind,attempt,commit,done,hit,flush=True)
   if any(re.search(r"damage=([1-9][0-9]*)",l) for l in hit):
    shot(kind);return True
  except RuntimeError as e:
   print("RY07_POWER_TRIAL",kind,attempt,str(e),flush=True)
 return False

try:
 wait_for(lambda:rows("TOYBOX_READY"))
 window=subprocess.check_output(["xdotool","search","--onlyvisible","--name","STICKMAN"],text=True).splitlines()[-1]
 key("windowfocus",window)
 wait_ticks(60)
 report("new_asset_bank",any("audio_groups=27" in l for l in rows("RY07_DELIVERIES ")) and any("groups=27" in l for l in rows("RY07_AUDIO ")))
 report("rig_gear",len({re.search(r"actor=(\S+)",l)[1] for l in rows("RY07_GEAR ") if "asset=res://assets/ry07/" in l})==4)
 report("boss_hp",all(any("actor="+actor+" hp="+str(hp) in l for l in rows("RY07_BOSS_HP ")) for actor,hp in [("toybox.brace",110),("toybox.rebound",105),("toybox.rare_showboat",140)]))
 shot("identity")
 # New sprint on ordinary movement; no state injection.
 reset();hold(["Shift_L","s"],55);wait_ticks(12)
 report("authored_sprint",any("active=true" in l and "clip=sprint" in l for l in rows("RY07_SPRINT ")))
 shot("sprint")
 reset();key("keydown","w")
 try:tap("q")
 finally:key("keyup","w")
 wait_ticks(35)
 report("bob_acknowledged",any("clip=fight_bob" in l for l in rows("RY07_EVADE ")))
 report("charge_contact",power_trial("charge","k",True))
 report("spin_contact",power_trial("spin","u"))
 report("burst_contact",power_trial("burst","o"))
 all_hits=rows("RY07_POWER_CONTACT ")
 groups={}
 for l in all_hits:
  m=re.search(r"action=(\S+) serial=(\d+) target=(\S+) count=(\d+) damage=(\d+)",l)
  if m:
   kind,serial,target,count,damage=m.groups()
   # reset can reuse serial, so per activation count is reset at count1.
   k=(kind,serial)
   if int(count)==1:groups[k]=[]
   groups.setdefault(k,[]).append((target,int(count)))
 report("power_caps",bool(groups) and all(len({t for t,_ in v})==len(v) and max(n for _,n in v)<={"charge":1,"spin":3,"burst":4}[k[0]] for k,v in groups.items()))
 report("charge_loop_lifecycle",any("cue=charge_loop on=true" in l for l in rows("RY07_LOOP ")) and any("cue=charge_loop on=false" in l for l in rows("RY07_LOOP ")))
 # Group sparring uses only ordinary input. Distinguish attempted hits from
 # actual contact, and prove simultaneous commitments do not exceed one.
 group_hits=False; group_seen=set(); group_slots=True; group_skills=set()
 for attempt in range(4):
  reset(); tap("m"); tap("f")
  n=len(rows("RY07_POWER_CONTACT ")); proof_n=len(rows("RY06_NPC_PROOF ")); boss_n=len(rows("RY07_BOSS_COMMIT "))
  # Let the opponents close before triggering the area attack. Vary approach.
  hold(["w"],16+attempt*8); wait_ticks(55+attempt*12)
  for button in ("o","j","u","j"):
   tap(button);wait_ticks(45)
  contacts=rows("RY07_POWER_CONTACT ")[n:]
  grouped={}
  for l in contacts:
   m=re.search(r"action=burst serial=(\d+) target=(\S+) count=(\d+) damage=(\d+)",l)
   if m and int(m[4])>0:grouped.setdefault(m[1],set()).add(m[2])
  group_hits=group_hits or any(len(v)>=2 for v in grouped.values())
  slots={}
  for l in rows("RY06_NPC_PROOF ")[proof_n:]:
   a=re.search(r"actor=(\S+).*?tick=(\d+).*?committed=(true|false)",l)
   if a:
    group_seen.add(a[1])
    if a[3]=="true":slots.setdefault(a[2],set()).add(a[1])
  group_slots=group_slots and all(len(v)<=1 for v in slots.values())
  for l in rows("RY07_BOSS_COMMIT ")[boss_n:]:
   m=re.search(r"skill=(\S+).*?warning_ms=(\d+)",l)
   if m and int(m[2])>0:group_skills.add(m[1])
  print("RY07_GROUP_TRIAL",attempt,"burst_targets",grouped,"actors",sorted(group_seen),"skills",sorted(group_skills),flush=True)
  shot("group_"+str(attempt))
  if group_hits and len(group_seen)>=3 and len(group_skills)>=2:break
 report("group_three_observed",len(group_seen)>=3)
 report("group_slot_exclusive",len(group_seen)>=3 and group_slots)
 report("burst_multi_target",group_hits)
 report("boss_distinct_skills",len(group_skills)>=2)
 reset();enter();n=len(rows("RY07_CAMERA "))
 set_view("front");wait_ticks(36);shot("inspection_front")
 set_view("left");wait_ticks(36);shot("inspection_left")
 set_view("chase");wait_ticks(36)
 records=rows("RY07_CAMERA ")[n:]
 report("camera_present",any("view=1 " in l for l in records) and any("view=2 " in l for l in records) and any("view=0 " in l for l in records))
 # Normal input; verify actual engine force and bounded fuel rather than key ack alone.
 hold(["Shift_L","w"],40);wait_ticks(12)
 report("boost_actual",any("active=true" in l and float(re.search(r"thrust_N=([-\d.eE+]+)",l)[1])>0 and "failed=false" in l for l in rows("RY07_BOOST ")))
 shot("boost")
 tap("Escape")
 p.wait(timeout=15)
 report("clean_exit",p.returncode==0)
 report("strict_diagnostics",not any(re.search(r"(^ERROR:|SCRIPT ERROR|Parse Error|ObjectDB instances leaked|RID allocations of type)",l) for l in read().splitlines()))
except Exception as e:
 print("RY07_DRIVER_EXCEPTION",repr(e),flush=True)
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
 print("RY07_INITIAL_RESULT",json.dumps(results),flush=True)
sys.exit(0 if len(results)==18 and all(results.values()) else 1)
