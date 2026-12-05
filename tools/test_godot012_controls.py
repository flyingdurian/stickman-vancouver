"""Drive exact exported Linux build through ordinary X11 keyboard events; no state mutation."""
from pathlib import Path
import os,subprocess,time,re,math,json,sys
from PIL import ImageGrab
import threading
root=Path("builds/engine012").resolve()
log=root/"controls.log"; exe=root/"Linux/stickman_rainline_05.x86_64"
f=log.open("w")
p=subprocess.Popen([str(exe),"--resolution","960x540","--position","0,0","--max-fps","60","--audio-driver","Dummy","--","--feel-trace"],stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,LIBGL_ALWAYS_SOFTWARE="1"))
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
 # Three parked cycles, actual normal input.
 for trial in range(3):
  reset();enter();start=drive_row()
  exits=len(rows("RY02_EXIT"));tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(30)
  enters=len(rows("RY02_ENTER"));tap("e");wait_for(lambda:len(rows("RY02_ENTER"))>enters);wait_ticks(30)
  end=drive_row()
  report("parked_"+str(trial),dist(start["pos"],end["pos"])<.12 and ang(start["yaw"],end["yaw"])<.06 and end["hp"]==100)
 # Weak barrier: same throttle until breakthrough, then brake. No teleport.
 reset();enter();set_view("front");wait_ticks(12);shot("intact");set_view("chase")
 n=len(rows("RY03_BREAKTHROUGH"))
 hold(["w"],186);wait_ticks(12)
 report("weak_breakthrough",len(rows("RY03_BREAKTHROUGH"))>n)
 report("weak_panels",len(rows("RY03_PANEL"))>=4)
 report("weak_approach",bool(rows("RY03_APPROACH hard=false")))
 set_view("front");wait_ticks(12);shot("weak_after");set_view("chase")
 hold(["space"],90);wait_ticks(150)
 pre=drive_row();exits=len(rows("RY02_EXIT"));damage=len(rows("TOYBOX_CAR_DAMAGE"))
 tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(150)
 report("weak_exit_stable",len(rows("TOYBOX_CAR_DAMAGE"))==damage)
 # C is a normal-control comparison mode reset. Identical starting car and target distance.
 tap("c");wait_ticks(60);enter()
 n=len(rows("RY03_BREAKTHROUGH"));damage=len(rows("TOYBOX_CAR_DAMAGE"))
 hold(["w"],186);wait_ticks(12)
 end=drive_row()
 report("hard_stops",len(rows("RY03_BREAKTHROUGH"))==n and end["pos"][2]<8.0 and abs(end["speed"])<1.5)
 report("hard_damage",len(rows("TOYBOX_CAR_DAMAGE"))>damage and end["hp"]<100)
 report("localized_deform",bool(rows("RY03_DEFORM")))
 hp=end["hp"];hold(["w"],90);report("hard_hold_no_repeat_damage",drive_row()["hp"]==hp)
 hold(["space"],45);hold(["s"],85);hold(["space"],45)
 set_view("front");wait_ticks(12);shot("hard_after");set_view("chase")
 before=len(rows("RY04_DAMAGE region=front"));hold(["w"],140);hold(["space"],60);report("repeat_front",len(rows("RY04_DAMAGE region=front"))>before)
 hold(["s"],240);hold(["space"],60);report("rear_damage",bool(rows("RY04_DAMAGE region=rear")))
 n=len(rows("RY05_INSPECT "));set_view("rear");wait_ticks(24);shot("rear_after");report("inspection_rear",inspection_ok("rear",n));set_view("chase")
 hold(["space"],90);wait_ticks(150)
 exits=len(rows("RY02_EXIT"));damage=len(rows("TOYBOX_CAR_DAMAGE"))
 tap("e");wait_for(lambda:len(rows("RY02_EXIT"))>exits);wait_ticks(150)
 report("hard_exit_stable",len(rows("TOYBOX_CAR_DAMAGE"))==damage)
 tap("c");wait_ticks(60)
 tap("j");wait_ticks(45);report("far_whiff",bool(rows("FEEL_WHIFF")))
 hold(["w"],40);wait_ticks(12)
 before=len(rows("TOYBOX_CONTACT player->"))
 tap("f");tap("j");wait_ticks(30)
 if len(rows("TOYBOX_CONTACT player->"))==before:
  hold(["w"],24);tap("j");wait_ticks(45)
 report("light_contact",len(rows("TOYBOX_CONTACT player->"))>before)
 hold(["a"],10);tap("q");wait_ticks(30);report("evade",bool(rows("RY03_EVADE")))
 hold(["w"],18);tap("k");wait_ticks(60)
 hold(["w"],18);tap("l");wait_ticks(60);shot("combat")
 wait_ticks(180)
 report("retaliation",any("->player" in l for l in rows("TOYBOX_CONTACT")))
 report("art007_clips",any("clips=30" in l for l in rows("RY04_ART")))
 report("module_detach",bool(rows("RY04_DETACH")))
 report("single_resolver",len(rows("TOYBOX_CONTACT player->"))==len(rows("RY03_HIT")))
 report("kick_attempt",any("kick=true" in l for l in rows("RY02_SWING")))
 # ENGINE-011B extra normal-input probes. A failed attempt remains a failed gate.
 report("cargo_secondary_contact",any("source=CascadeCrate" in l for l in rows("RY04_CARGO_EDGE")))
 def acquire_parry():
  reset();hold(["w"],40);wait_ticks(6);tap("f");tap("j");wait_ticks(28)
  parries=len(rows("RY04_PARRY_SUCCESS"))
  for attempt in range(6):
   n=len(rows("RY03_AI"))
   def next_cue():
    for l in rows("RY03_AI")[n:]:
     m=re.search(r"actor=(\S+).*contact_at=(\d+)",l)
     if m and int(m[2])>tick()+4:return m[1],int(m[2])
    return None
   try:target,at=wait_for(next_cue,timeout=6)
   except RuntimeError:break
   if tick()<at-8:wait_for(lambda:tick()>=at-8)
   hold(["b"],14)
   if len(rows("RY04_PARRY_SUCCESS"))>parries:
    return re.search(r"actor=(\S+)",rows("RY04_PARRY_SUCCESS")[-1])[1]
  return None
 def chain_probe(sequence):
  expected=["light","light","heavy"] if sequence==["j","j","k"] else ["light","kick"]
  for attempt in range(3):
   baseline=len(rows("RY04_COMBO"))
   target=acquire_parry()
   if not target:continue
   hold(["w"],6)
   for i,button in enumerate(sequence):
    start=len(rows("FEEL_SWING"))
    tap(button)
    try:line=wait_for(lambda:rows("FEEL_SWING")[-1] if len(rows("FEEL_SWING"))>start else None,timeout=4)
    except RuntimeError:break
    began=int(re.search(r"start=(\d+)",line)[1])
    # After active contact and before authored recovery ends; advance by actual physics ticks.
    if i<len(sequence)-1:
     t=tick()
     if t<began+14:hold(["w"],began+14-t)
    else:wait_ticks(55)
   for line in rows("RY04_COMBO")[baseline:]:
    m=re.search(r"sequence=(\[.*?\])",line)
    if m and "target="+target+" " in line:
     try:
      if json.loads(m[1])==expected:return True
     except ValueError:pass
  return False
 report("normal_jjk_chain",chain_probe(["j","j","k"]))
 report("normal_jl_chain",chain_probe(["j","l"]))
 counters=len(rows("RY04_COUNTER"))
 actor=acquire_parry()
 report("normal_parry",bool(actor))
 if actor:
  hold(["w"],8);tap("j");wait_ticks(45)
 report("normal_counter",bool(actor and any("target="+actor+" " in l for l in rows("RY04_COUNTER")[counters:])))
 shot("parry_probe")
 # Separate side trials: same starting car and mirrored steering commands.
 for region,steer in [("side_L","a"),("side_R","d")]:
  reset();enter()
  n=len(rows("RY04_DAMAGE region="+region+" "))
  hold(["w",steer],126);hold(["w"],40);hold(["space"],60)
  contacts=rows("RY04_DAMAGE region="+region+" ")[n:]
  stage_one=any(re.search(r"stage=[12] ",l) for l in contacts)
  report("side_contact_"+region[-1],stage_one)
  # Sample while steering under power after damage, not only while stationary.
  start=len(rows("RY04_DRIVE_FUNCTION"))
  hold(["s",steer],42);hold(["space"],48)
  reduced=False
  for line in rows("RY04_DRIVE_FUNCTION")[start:]:
   m=re.search(r"steering_scale=([\d.]+).*steer=(-?[\d.]+).*throttle=(-?[\d.]+)",line)
   if m and float(m[1])<.99 and abs(float(m[2]))>.5 and abs(float(m[3]))>.5:reduced=True
  report("steering_command_reduced_"+region[-1],bool(stage_one and reduced))
  n=len(rows("RY05_INSPECT "));set_view("left" if region=="side_L" else "right")
  wait_ticks(24);shot(region+"_after");report("inspection_"+region,inspection_ok("left" if region=="side_L" else "right",n))
 # A parry in empty space must expire, with no counter granted.
 reset()
 opened=len(rows("RY04_PARRY_OPEN"));expired=len(rows("RY04_PARRY_EXPIRED"))
 successes=len(rows("RY04_PARRY_SUCCESS"));counters=len(rows("RY04_COUNTER"))
 tap("b");wait_ticks(24)
 report("empty_parry_expires",len(rows("RY04_PARRY_OPEN"))==opened+1 and len(rows("RY04_PARRY_EXPIRED"))==expired+1 and len(rows("RY04_PARRY_SUCCESS"))==successes and len(rows("RY04_COUNTER"))==counters)
 # Rapid presses may not rearm inside the 40-tick cooldown.
 tap("b");wait_ticks(6)
 report("parry_spam_cooldown",len(rows("RY04_PARRY_OPEN"))==opened+1)
 wait_ticks(48)
 tap("b");wait_ticks(18)
 report("parry_rearms_after_cooldown",len(rows("RY04_PARRY_OPEN"))==opened+2)
 # Visit each opponent through normal movement; require actual outgoing and incoming contacts.
 def encounter_probe(actor,route):
  reset()
  outgoing=len(rows("TOYBOX_CONTACT player->"+actor+" "))
  incoming=len(rows("RY03_NPC_HIT actor="+actor+" "))
  parries=len([l for l in rows("RY04_PARRY_SUCCESS") if "actor="+actor+" " in l])
  decisions=len(rows("RY03_AI actor="+actor+" "))
  for key_name,duration in route:hold([key_name],duration)
  tap("f");wait_ticks(6)
  for attempt in range(3):
   tap("j");wait_ticks(40)
   if len(rows("TOYBOX_CONTACT player->"+actor+" "))>outgoing:break
  hold(["b"],180)
  wait_ticks(45)
  actual_response=len(rows("RY03_NPC_HIT actor="+actor+" "))>incoming or len([l for l in rows("RY04_PARRY_SUCCESS") if "actor="+actor+" " in l])>parries
  shot(actor.split(".")[-1]+"_exchange")
  return len(rows("TOYBOX_CONTACT player->"+actor+" "))>outgoing and len(rows("RY03_AI actor="+actor+" "))>decisions and actual_response
 report("npc_brawler",encounter_probe("toybox.brace",[("w",40)]))
 report("npc_duelist",encounter_probe("toybox.rebound",[("d",36),("w",102)]))
 report("npc_heavy",encounter_probe("toybox.rare_showboat",[("a",24),("w",102),("a",24)]))
 cues=rows("RY04_AI_CUE")
 delay={"toybox.brace":26,"toybox.rebound":16,"toybox.rare_showboat":32}
 def correct_delay(line):
  m=re.search(r"actor=(\S+) serial=(\d+) visible_tick=(\d+) ready_tick=(\d+)",line)
  return bool(m and int(m[4])-int(m[3])>=delay.get(m[1],100000))
 report("npc_visible_cue_delay",bool(cues) and all(correct_delay(l) for l in cues))
 # Independent QA's same normal-input fall route, F stays ON. Every variant must
 # land through actual posed/rag-proxy contact, not merely select an animation.
 variants={"grounded_kick_L","grounded_strike_L","grounded_kick","grounded_strike"}
 observed=set()
 for attempt in range(8):
  reset()
  if attempt%4>=2:tap("j");wait_ticks(45)
  hold(["w"],40);tap("f");wait_ticks(6)
  baseline=len(rows("RY03_HIT"));selected=len(rows("RY05_GROUNDED_SELECT"))
  tap("k");wait_ticks(42)
  hold(["w"],18 if attempt<4 else 20)
  tap("l" if attempt%2==0 else "k");wait_ticks(55)
  for line in rows("RY03_HIT")[baseline:]:
   m=re.search(r"grounded=true.*clip=(\S+)",line)
   if m and m[1] in variants and any("focus=true" in q for q in rows("RY05_GROUNDED_SELECT")[selected:]):
    observed.add(m[1]);shot("focus_"+m[1])
  wait_ticks(100)
  if observed==variants:break
 for name in sorted(variants):report("focus_contact_"+name,name in observed)
 # Reproduce independent rear-only route and verify rear modules do not respawn.
 reset();enter()
 start=len(rows("RY04_DAMAGE region=rear "));parts=len(rows("RY04_DETACH"))
 hold(["s"],150);hold(["space"],60)
 hold(["w"],110);hold(["space"],60);hold(["s"],180);hold(["space"],90)
 rear_rows=rows("RY04_DAMAGE region=rear ")[start:]
 report("rear_severe_repeat",any("stage=1 " in l for l in rear_rows) and any("stage=2 " in l for l in rear_rows))
 report("rear_hood_bumper_detach",all(any("part="+part+" " in l for l in rows("RY04_DETACH")[parts:]) for part in ["rear_bumper","rear_trunk_lid"]))
 n=len(rows("RY05_INSPECT "));set_view("rear");wait_ticks(24)
 shot("rear_severe");report("inspection_rear_severe",inspection_ok("rear",n))
 set_view("chase")
 # Negative parry token expiry after an actually earned opening.
 n=len(rows("RY04_COUNTER_EXPIRED"));actor=acquire_parry()
 if actor:wait_ticks(120)
 report("counter_expired",bool(actor and any("target="+actor+" " in l for l in rows("RY04_COUNTER_EXPIRED")[n:])))




except Exception as e:
 print("FEEL_HARNESS_ERROR",repr(e),flush=True);results["harness_completed"]=False
finally:
 try:
  tap("Escape");p.wait(timeout=10)
 except Exception:
  p.terminate();p.wait(timeout=10)
 if recorder.poll() is None:
  recorder.send_signal(2)
  try:recorder.wait(timeout=20)
  except subprocess.TimeoutExpired:recorder.terminate();recorder.wait(timeout=10)
 capture_log.close()
 f.close()
 text=read()
 print(text,flush=True)
 report("no_script_errors","SCRIPT ERROR" not in text and "Parse Error" not in text)
 report("no_shutdown_leak","instances leaked" not in text and "resources still in use" not in text)
 (root/"controls-results.json").write_text(json.dumps(results,indent=2))
 print("FEEL_CONTROL_RESULT",json.dumps(results),flush=True)
sys.exit(0 if all(results.values()) else 1)
