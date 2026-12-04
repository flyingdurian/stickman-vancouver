"""Drive exact exported Linux build through ordinary X11 keyboard events; no state mutation."""
from pathlib import Path
import os,subprocess,time,re,math,json,sys
from PIL import ImageGrab
import threading
root=Path("builds/engine010").resolve()
log=root/"controls.log"; exe=root/"Linux/stickman_rainline_02.x86_64"
f=log.open("w")
p=subprocess.Popen([str(exe),"--resolution","960x540","--position","0,0","--max-fps","60","--audio-driver","Dummy","--","--feel-trace"],stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE="1"))
results={}
frames=[]
recording=True
record_start=time.monotonic()
def capture():
 while recording:
  try:
   im=ImageGrab.grab(); frames.append((time.monotonic()-record_start,im.copy()))
  except Exception: pass
  time.sleep(.5)
recorder=threading.Thread(target=capture,daemon=True)
recorder.start()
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
def enter():
 hold(["a"],68);hold(["s"],30);wait_ticks(12)
 before=len(rows("FEEL_ENTER"))
 tap("e");wait_for(lambda:len(rows("FEEL_ENTER"))>before)
 wait_ticks(30)
try:
 wait_for(lambda:rows("TOYBOX_READY"))
 window=subprocess.check_output(["xdotool","search","--onlyvisible","--name","STICKMAN"],text=True).splitlines()[-1]
 key("windowfocus",window)
 wait_ticks(30)
 shot("initial")
 # Repeat parked E/E/E with no movement or throttle; compare exact enter poses.
 for trial in range(3):
  reset();enter()
  start=drive_row()
  exits=len(rows("RY02_EXIT"))
  tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(30)
  enters=len(rows("RY02_ENTER"))
  tap("e");wait_for(lambda:len(rows("RY02_ENTER"))>enters);wait_ticks(30)
  end=drive_row()
  report("parked_pose_"+str(trial),dist(start["pos"],end["pos"])<.12 and ang(start["yaw"],end["yaw"])<.06 and end["hp"]==100)
 reset()
 # First free-play interaction: walk into the bowling lane, swing the actual tool.
 hold(["d"],90);hold(["w"],10);wait_ticks(12)
 tap("k");wait_ticks(60)
 if not rows("YARD_LAUNCH"):
  hold(["w"],12);tap("k");wait_ticks(60)
 report("ball_launch",bool(rows("YARD_LAUNCH")))
 wait_ticks(240)
 report("real_pin_chain",any(int(re.search(r"pins=(\d+)",v).group(1))>=3 for v in rows("YARD_CHAIN pins=")))
 shot("chain")
 reset()
 enter()
 initial=drive_row()
 tap("e");wait_ticks(45)
 report("parked_exit_no_damage",len(rows("FEEL_EXIT side="))>0 and not rows("TOYBOX_CAR_DAMAGE") and "car=100" in rows("FEEL_WALK")[-1])
 reset();enter()
 a=drive_row()
 hold(["a"],60);b=drive_row()
 report("idle_no_spin",ang(a["yaw"],b["yaw"])<.15 and dist(a["pos"],b["pos"])<.5)
 hold(["w"],75);c=drive_row()
 report("forward_straight",dist(b["pos"],c["pos"])>1.5 and ang(b["yaw"],c["yaw"])<.25 and c["speed"]>1)
 hold(["w","d"],45);d=drive_row()
 report("turn_under_throttle",ang(c["yaw"],d["yaw"])>.10)
 hold(["space"],60);e=drive_row()
 report("braking",abs(e["speed"])<max(1.0,abs(d["speed"])*.6))
 hold(["s"],60);g=drive_row()
 report("reverse",g["speed"]<-.5)
 hold(["space"],30);tap("e");wait_ticks(30)
 report("exit",len(rows("FEEL_EXIT side="))>0)
 print("DRIVE_SAMPLES",json.dumps(dict(initial=a,idle=b,forward=c,turn=d,brake=e,reverse=g)),flush=True)
 reset();enter()
 before=len(rows("TOYBOX_CAR_DAMAGE"))
 hold(["w"],210);wait_ticks(30)
 report("collision_damage",len(rows("TOYBOX_CAR_DAMAGE"))>before)
 report("bumper_detach",len(rows("FEEL_BUMPER"))>0)
 report("crash_fracture",len(rows("TOYBOX_FRACTURE"))>0)
 shot("crash")
 hold(["space"],60);wait_ticks(60)
 hp_before=drive_row()["hp"]
 damage_before=len(rows("TOYBOX_CAR_DAMAGE"))
 exits=len(rows("RY02_EXIT"))
 tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(150)
 report("post_crash_exit_no_secondary_damage",len(rows("TOYBOX_CAR_DAMAGE"))==damage_before and "car="+str(int(hp_before)) in rows("FEEL_WALK")[-1])
 # Longer throttle reproduction, fresh reset and independent denominator.
 for trial in range(3):
  reset();enter();damage_before=len(rows("TOYBOX_CAR_DAMAGE"))
  hold(["w"],258);hold(["space"],72);wait_ticks(150)
  pre=drive_row();new_damage=len(rows("TOYBOX_CAR_DAMAGE"))
  exits=len(rows("RY02_EXIT"))
  tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(150)
  report("long_crash_exit_"+str(trial),new_damage>damage_before and pre["hp"]<100 and abs(pre["speed"])<.15 and len(rows("TOYBOX_CAR_DAMAGE"))==new_damage and "car="+str(int(pre["hp"])) in rows("FEEL_WALK")[-1])
 report("cascade",len(rows("RY02_CASCADE"))>=2)
 reset()
 tap("j");wait_ticks(45)
 report("far_whiff",len(rows("FEEL_WHIFF"))>0)
 hold(["w"],40);wait_ticks(12)
 before=len(rows("TOYBOX_CONTACT player->"))
 tap("j");wait_ticks(30)
 if len(rows("TOYBOX_CONTACT player->"))==before:
  hold(["w"],30);tap("j");wait_ticks(45)
 report("light_contact",len(rows("TOYBOX_CONTACT player->"))>before)
 # walk into range again after persistent knockback, then heavy swing.
 hold(["w"],30);tap("k");wait_ticks(60)
 if not rows("FEEL_FALL"):
  hold(["w"],30);tap("k");wait_ticks(60)
 report("heavy_same_rig_fall",any("rig_visible=true" in x for x in rows("FEEL_FALL")))
 shot("combat")
 wait_ticks(150)
 report("recovery",any("same_rig=true" in x for x in rows("TOYBOX_RECOVERY")))
 report("retaliation",any("->player" in l for l in rows("TOYBOX_CONTACT")))
 report("localized_hit",bool(rows("RY02_HIT")))
 hold(["w"],18);tap("l");wait_ticks(60)
 report("kick_attempt",any("kick=true" in l for l in rows("RY02_SWING")))
 print("KICK_CONTACT_COUNT",len([l for l in rows("RY02_HIT") if "kick=true" in l]),flush=True)
 tap("i");wait_ticks(30);shot("shop");tap("i")
 tap("t");wait_ticks(30)
 report("reset",any("wall=65 car=100" in l for l in rows("FEEL_WALK")[-3:]))
except Exception as e:
 print("FEEL_HARNESS_ERROR",repr(e),flush=True);results["harness_completed"]=False
finally:
 try:
  tap("Escape");p.wait(timeout=10)
 except Exception:
  p.terminate();p.wait(timeout=10)
 recording=False
 recorder.join(timeout=2)
 frame_dir=root/"frames"
 frame_dir.mkdir(exist_ok=True)
 times=[]
 for i,(ts,im) in enumerate(frames):
  im.save(frame_dir/("%05d.jpg"%i),quality=80)
  times.append({"frame":i,"seconds":round(ts,3)})
 (root/"frame-times.json").write_text(json.dumps(times))
 f.close()
 text=read()
 print(text,flush=True)
 report("no_script_errors","SCRIPT ERROR" not in text and "Parse Error" not in text)
 report("no_shutdown_leak","instances leaked" not in text and "resources still in use" not in text)
 (root/"controls-results.json").write_text(json.dumps(results,indent=2))
 print("FEEL_CONTROL_RESULT",json.dumps(results),flush=True)
sys.exit(0 if all(results.values()) else 1)
