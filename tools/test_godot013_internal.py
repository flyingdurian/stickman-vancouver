"""ENGINE-013 internal graphical source smoke; ordinary keyboard only, no state injection."""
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
try:
 wait_for(lambda:rows("TOYBOX_READY"))
 window=subprocess.check_output(["xdotool","search","--onlyvisible","--name","STICKMAN"],text=True).splitlines()[-1]
 key("windowfocus",window)
 wait_ticks(60)
 report("stylized_four_rigs",len({re.search(r"actor=(\S+)",l)[1] for l in rows("RY06_RIG ") if "bones=18" in l})==4)
 report("audio_bank_loaded",any("cue_groups=20" in l for l in rows("RY06_AUDIO ")))
 shot("stylized")
 tap("y");wait_ticks(60);shot("original_fallback");tap("y");wait_ticks(60)
 # Held movement while entering a real attack: never release W until recovery.
 engage()
 n=len(rows("RY06_PLANT "))
 start=len(rows("RY06_COMMIT "))
 key("keydown","w")
 try:
  tap("j");wait_for(lambda:len(rows("RY06_COMMIT "))>start,timeout=8)
  wait_ticks(36)
 finally:key("keyup","w")
 wait_ticks(18)
 planted=[l for l in rows("RY06_PLANT ")[n:] if "committed=true" in l and "input=1.0" in l]
 report("held_w_planted",bool(planted) and all("voluntary_mps=0.0" in l for l in planted))
 report("ordinary_jjk",ordinary_chain(["j","j","k"]))
 report("ordinary_jl",ordinary_chain(["j","l"]))
 n=len(rows("RY03_HIT "));launches=len(rows("RY06_LAUNCH "))
 for attempt in range(4):
  engage()
  if attempt:hold(["w"],4*attempt);wait_ticks(12)
  try:launch_key("l",shift=True);wait_ticks(75)
  except RuntimeError:continue
  if any("clip=high_kick_" in l for l in rows("RY03_HIT ")[n:]):break
 report("high_kick_contact",any("clip=high_kick_" in l for l in rows("RY03_HIT ")[n:]))
 report("high_kick_physical_launch",any("target=toybox.brace action=" in l for l in rows("RY06_LAUNCH ")[launches:]))
 shot("high_kick")
 # Concentrated real front impacts with backing distance and manual-key steering.
 reset();tap("c");wait_ticks(60);enter();shot("car_intact")
 start=len(rows("RY06_CRUSH "));stages=len(rows("RY04_STAGE "))
 for attempt in range(7):
  hit=drive_toward("w",7,9,540,True)
  hold(["space"],60)
  print("RY06_ROUTE attempt",attempt,"hit",hit,"state",drive_row(),flush=True)
  if any("failed=true" in l for l in rows("RY06_FORCE ")[-3:]):break
  if attempt==0:
   n=len(rows("RY06_CRUSH "))
   hold(["w"],90)
   report("held_throttle_no_extra_damage",len(rows("RY06_CRUSH "))==n)
   hold(["space"],60)
  drive_toward("s",7,-6,540)
  hold(["space"],60)
 front=[l for l in rows("RY06_CRUSH ")[start:] if "region=front " in l]
 report("repeated_front_contacts",len(front)>=3)
 report("terminal_visual_stage",any("stage=5 " in l for l in front))
 report("genuine_deep_stage",any(re.search(r"stage=[345] ",l) for l in rows("RY04_STAGE ")[stages:]))
 report("glass_transition",any("windshield" in l or "rear_window" in l for l in rows("RY06_COMPONENT ")))
 report("wheel_transition",any("id=wheel_" in l for l in rows("RY06_COMPONENT ")))
 report("genuine_component_debris",bool(rows("RY06_DETACH ")))
 report("new_audio_contact_events",any(any(c in l for c in ("buckle","glass","detach","engine_cutout")) for l in rows("RY06_AUDIO_START ")))
 frame_start=len(rows("RY06_FRAMING "))
 for side in ("front","left","rear","right"):
  set_view(side);wait_ticks(18);shot("wreck_"+side)
 frame_rows=rows("RY06_FRAMING ")[frame_start:]
 report("four_hud_safe_views",all(any("side="+side+" " in l and "visible=12 total=12 frame_ok=true" in l for l in frame_rows) for side in ("front","left","rear","right")))
 # Report requested-face occlusion separately; alternative overhead views
 # satisfy framing, never claim the obstructed face has become visible.
 for side in ("front","left","rear","right"):
  final=[l for l in frame_rows if "side="+side+" " in l]
  if final:print("RY06_FACE_RESULT",side,final[-1],flush=True)
 report("inspection_disclosed_alternative",all("mode=requested" in l or "mode=elevated alternative" in l for l in frame_rows))
 set_view("chase")
 n=len(rows("RY06_FORCE "));hold(["w"],90);hold(["s"],90);hold(["space"],90)
 failed=[l for l in rows("RY06_FORCE ")[n:] if "failed=true" in l and ("throttle=1.0" in l or "throttle=-1.0" in l)]
 report("terminal_zero_propulsion",bool(failed) and any("throttle=1.0" in l for l in failed) and any("throttle=-1.0" in l for l in failed) and all("thrust_N=0.0" in l or "thrust_N=-0.0" in l for l in failed))
 # One-shot, visible independent collision fixture. It launches its own
 # rigid body; no direct mutation of the sedan's damage or velocity.
 failures=rows("RY06_PROPULSION_FAILED ")
 latch=int(re.search(r"tick=(\d+)",failures[-1])[1]) if failures else None
 offset=len(read().splitlines());before_release=len(rows("RY06_SLED_RELEASE "))
 tap("v");wait_ticks(150)
 segment=read().splitlines()[offset:]
 later=False;pending=False
 for l in segment:
  if l.startswith("RY06_CRUSH "):
   m=re.search(r"before=([\d.eE+-]+) after=([\d.eE+-]+).*tick=(\d+)",l)
   pending=bool(latch is not None and m and float(m[2])>float(m[1]) and int(m[3])>latch and "failed_before=true" in l and "failed_after=true" in l)
  elif l.startswith("RY03_IMPACT "):
   if pending and "body=RecoveryImpactSled " in l and int(re.search(r"episode_start=(\d+)",l)[1])>latch:
    later=True;print("LATE_CONTACT_PROOF",l,flush=True)
   pending=False
 n=len(rows("RY06_FORCE "));hold(["w"],30);hold(["s"],30)
 post=rows("RY06_FORCE ")[n:]
 report("late_post_cutout_contact",later and len(rows("RY06_SLED_RELEASE "))==before_release+1 and bool(post) and all("failed=true" in l and ("thrust_N=0.0 " in l or "thrust_N=-0.0 " in l) for l in post))
 shot("wreck_late_contact")
 baseline=len(rows("RY02_EXIT"));tap("e");wait_ticks(90)
 report("exit_after_damage",len(rows("RY02_EXIT"))>baseline)
 reset()
 report("reset_restores_integrity",any("hp=100" in l for l in rows("RY03_STATUS ")[-3:]) or (bool(rows("FEEL_WALK ")) and "car=100" in rows("FEEL_WALK ")[-1]))
except Exception as e:
 print("FEEL_HARNESS_ERROR",repr(e),flush=True);results["harness_completed"]=False
finally:
 try:
  tap("Escape");p.wait(timeout=12)
 except Exception:
  p.terminate();p.wait(timeout=12)
 if recorder.poll() is None:
  recorder.send_signal(2)
  try:recorder.wait(timeout=20)
  except subprocess.TimeoutExpired:recorder.terminate();recorder.wait(timeout=10)
 capture_log.close();f.close()
 data=read();print(data,flush=True)
 report("no_script_errors",not re.search(r"(?m)^(?:SCRIPT ERROR|ERROR:|Parse Error)",data) and "GDScript backtrace" not in data)
 report("no_shutdown_leak","instances leaked" not in data and "resources still in use" not in data)
 (root/"controls-results.json").write_text(json.dumps(results,indent=2))
 print("FEEL_CONTROL_RESULT",json.dumps(results),flush=True)
sys.exit(0 if all(results.values()) else 1)
