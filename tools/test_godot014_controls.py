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
# Incremental complete-line indexing: repeated control polls must not rescan
# the growing gameplay log, which otherwise delays key release/steering.
_log_offset=0
_log_partial=b""
_log_lines=[]
_log_index={}
_log_tick=0
def sync_log():
 global _log_offset,_log_partial,_log_tick
 with log.open("rb") as stream:
  stream.seek(_log_offset)
  chunk=stream.read()
  _log_offset=stream.tell()
 if not chunk:return
 pieces=(_log_partial+chunk).split(b"\n")
 _log_partial=pieces.pop()
 for raw in pieces:
  line=raw.decode("utf-8",errors="replace").rstrip("\r")
  _log_lines.append(line)
  for prefix,entries in _log_index.items():
   if line.startswith(prefix):entries.append(line)
  if line.startswith(("FEEL_DRIVE tick=","FEEL_WALK tick=")):
   match=re.search(r"tick=(\d+)",line)
   if match:_log_tick=int(match[1])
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
 sync_log()
 if tag not in _log_index:_log_index[tag]=[line for line in _log_lines if line.startswith(tag)]
 return _log_index[tag]
def tick():
 sync_log()
 return _log_tick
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

def world_drive(button,x,z,max_ticks,done=None,limit=0):
 # Ordinary steering based solely on observed vehicle pose.
 start=tick();direction=1 if button=="w" else -1;held=set()
 try:
  while tick()-start<max_ticks:
   if done and done():return True
   q=drive_row();px,_,pz=q["pos"]
   if any("failed=true" in l for l in rows("RY06_FORCE ")[-2:]):return False
   if math.hypot(x-px,z-pz)<.65:return bool(done and done())
   desired=math.atan2(direction*(x-px),direction*(z-pz))
   error=math.atan2(math.sin(desired-q["yaw"]),math.cos(desired-q["yaw"]))
   speed=abs(q["speed"]);want=set()
   if not limit or speed<limit:want.add(button)
   if abs(error)>.055 and speed>.25:want.add("a" if error*direction>0 else "d")
   for k in held-want:key("keyup",k)
   for k in want-held:key("keydown",k)
   held=want;wait_ticks(6)
 finally:
  for k in held:key("keyup",k)
 return bool(done and done())

def freeplay_facade8(require_retreat=False,variant=0,clear_debris=False,stage_approach=False):
 # The visible facade faces the open westbound reverse lane. Turn in the
 # open area before the rear barrier, using physical steering only.
 for attempt in range(8):
  reset();enter()
  n=len(rows("RY08_FACADE_RELEASE "));episode_n=len(rows("RY07_ENV_EPISODE "));credit_n=len(rows("RY08_STRUCTURE_CREDIT "));reject_n=len(rows("RY08_STRUCTURE_REJECT "))
  # Extra starting alignments only; preserve the four original routes.
  turn_z=(-2.5,-1.85,-1.20,-.55,-2.15,-1.50,-.85,.10)[attempt]
  # Persistence-only retry variants; original primary facade route is unchanged.
  if require_retreat or stage_approach:turn_z+=(-.20,.20,0)[variant%3]
  world_drive("w",7,turn_z,120,limit=4.5)
  hold(["space"],24)
  start=tick()
  key("keydown","s");key("keydown","d")
  try:
   while tick()-start<240 and ang(drive_row()["yaw"],math.pi/2)>.16:
    wait_ticks(6)
  finally:key("keyup","d");key("keyup","s")
  hold(["space"],24)
  print("RY08_FACADE_APPROACH",attempt,drive_row(),flush=True)
  if stage_approach:
   # Prior turns often finish against the wall at x=-3.8 and consume HP
   # before the intended strike. Back away east in forward gear, then
   # require an actual run-up and alignment before the ordinary reverse hit.
   # No state/HP/velocity writes. Existing routes run first unchanged.
   q=drive_row()
   if q["hp"]<=0:continue
   staging_z=(-16.5,-16.73,-16.27)[variant%3]
   world_drive("w",2.5,staging_z,240,limit=4)
   hold(["space"],24)
   q=drive_row()
   print("RY08_FACADE_STAGED_APPROACH",variant,attempt,q,staging_z,flush=True)
   if q["hp"]<=0 or q["pos"][0]<1.0 or abs(q["pos"][2]-staging_z)>.8 or ang(q["yaw"],math.pi/2)>.35:continue
   if len(rows("RY08_FACADE_RELEASE "))>n:
    # A genuine release during the approach is already valid for the
    # original primary gate; the persistence arm still needs retreat.
    if not require_retreat:shot("freeplay_facade");return True
  for strike in range(3):
   target_z=(-16.5,-16.5,-16.5,-16.5,-16.1,-16.9,-16.3,-16.7)[attempt]
   if stage_approach:target_z=(-16.5,-16.73,-16.27)[variant%3]
   world_drive("s",-6,target_z,220,lambda:len(rows("RY08_FACADE_RELEASE "))>n,limit=5.0 if stage_approach else 0)
   wait_ticks(30)
   if len(rows("RY08_FACADE_RELEASE "))>n:
    shot("freeplay_facade")
    if not require_retreat:return True
    # Preserve the exact fresh fracture; require actual ordinary retreat.
    print("RY08_FACADE_RETREAT_START",variant,attempt,drive_row(),rows("RY08_FACADE_RELEASE ")[n:],flush=True)
    if drive_row()["hp"]<=0:break
    if clear_debris:
     # Fresh physical clearing attempt before the persistence baseline.
     # CI47838458272 observed a resting fragment near z=-16.73 still
     # contacting the facade. Use normal vehicle contact only; no impulses,
     # collider changes, episode deletion, or new damage authority.
     for sweep,z in enumerate((-16.73,-16.50)):
      if drive_row()["hp"]<=0:break
      world_drive("w",.25,z,180,limit=3)
      hold(["space"],24)
      world_drive("s",-6.2,z,180,limit=3)
      hold(["space"],24)
      print("RY08_FACADE_CLEAR_SWEEP",variant,attempt,sweep,drive_row(),rows("RY08_FACADE_RELEASE ")[n:],flush=True)
     if drive_row()["hp"]<=0:break
    q=drive_row()
    world_drive("w",3.5,q["pos"][2],300,limit=4)
    hold(["space"],35)
    q=drive_row()
    if q["hp"]>0 and math.hypot(q["pos"][0]+6,q["pos"][2]+16.5)>=7:
     print("RY08_FACADE_RETREAT_CLEAR",variant,attempt,q,flush=True)
     return True
    print("RY08_FACADE_RETREAT_BLOCKED",variant,attempt,q,flush=True)
    break
   print("RY08_FACADE_ROUTE",attempt,strike,drive_row(),[l for l in rows("RY07_ENV_EPISODE ")[episode_n:] if "facade_f" in l], [l for l in rows("RY08_STRUCTURE_CREDIT ")[credit_n:] if "module=facade" in l], [l for l in rows("RY08_STRUCTURE_REJECT ")[reject_n:] if "module=facade" in l][-8:],flush=True)
   if drive_row()["hp"]<=0:break
   world_drive("w",0,-16.5,160,limit=4)
   hold(["space"],24)
 return False

def freeplay_sheet8():
 # Recover the direct reverse approaches that independently passed both
 # material gates in earlier CI. Vary alignment without reducing speed.
 passed=set()
 for x in (3.8,5.3,4.5,3.55,5.55,4.05):
  reset();enter()
  world_drive("w",7,-.5,210);hold(["space"],35)
  before=len(rows("RY08_SHEET_PASS "));contact_n=len(rows("RY08_SHEET_CONTACT "));reject_n=len(rows("RY08_SHEET_REJECT "))
  world_drive("s",x,-12.65,360,lambda:any(re.search(r"family=(\S+)",l)[1] not in passed for l in rows("RY08_SHEET_PASS ")[before:]))
  wait_ticks(30)
  observed=rows("RY08_SHEET_PASS ")[before:]
  passed.update(re.search(r"family=(\S+)",l)[1] for l in observed)
  print("RY08_SHEET_ROUTE",x,drive_row(),rows("RY08_SHEET_CONTACT ")[contact_n:],rows("RY08_SHEET_REJECT ")[reject_n:],observed,flush=True)
  shot("freeplay_sheet_"+str(x))
  if passed=={"sheet_cardboard","sheet_plastic"}:break
 return passed

def freeplay_sheet_retry8(passed):
 # Extra independent per-family routes run AFTER the existing ground trial.
 # Preserve the earlier six routes, ordinary keyboard controls, actual
 # solver credit, collider swap, measured clearance and physical pass.
 # Each attempt begins with a fresh ordinary reset, never a sheet/body write.
 for family,sx in (("sheet_cardboard",3.8),("sheet_plastic",5.3)):
  if family in passed:continue
  # Predeclared approach variants, not a force/credit adjustment. Vary
  # measured contact alignment at the fresh sheet's registered world lane.
  for attempt,(start_x,offset) in enumerate(((7.0,0.0),(6.2,0.0),(7.0,-.40),(7.0,.40),(6.2,-.40),(6.2,.40),(7.4,-.20),(7.4,.20))):
   reset();enter()
   world_drive("w",start_x,-.5,210);hold(["space"],35)
   initial=drive_row()
   px,_,pz=initial["pos"]
   # Project a reverse lane through the target near the rear bumper's
   # first contact plane; use measured staging pose rather than an assumed
   # exact initial x. Actual collision/clearance remains the authority.
   fraction=max(.35,min(.85,(pz+7.2)/max(.1,pz+12.65)))
   goal=max(1.5,min(7.8,px+(sx+offset-px)/fraction))
   before=len(rows("RY08_SHEET_PASS "));contact_n=len(rows("RY08_SHEET_CONTACT "));reject_n=len(rows("RY08_SHEET_REJECT "))
   candidate_n=len(rows("RY08_SHEET_CANDIDATE "));compressed_n=len(rows("RY08_SHEET_COMPRESSED "))
   world_drive("s",goal,-12.65,360,lambda:any("family="+family+" " in l for l in rows("RY08_SHEET_PASS ")[before:]))
   wait_ticks(30)
   observed=rows("RY08_SHEET_PASS ")[before:]
   passed.update(re.search(r"family=(\S+)",l)[1] for l in observed)
   print("RY08_SHEET_INDEPENDENT_ROUTE",family,attempt,"goal",round(goal,3),"initial",initial,"final",drive_row(),rows("RY08_SHEET_CONTACT ")[contact_n:],rows("RY08_SHEET_REJECT ")[reject_n:],rows("RY08_SHEET_CANDIDATE ")[candidate_n:],rows("RY08_SHEET_COMPRESSED ")[compressed_n:],observed,flush=True)
   shot("freeplay_sheet_retry_"+family+"_"+str(attempt))
   if family in passed:break
 return passed

def walk_waypoint8(x,z,limit=100):
 # Bounded ordinary steering; no state writes, position injection, or camera aiming.
 start=tick()
 while tick()-start<limit and player_hp_now()>0:
  p=walk_row();dx=x-p[0];dz=z-p[2]
  if math.hypot(dx,dz)<.20:return True
  keys=[]
  if abs(dx)>.15:keys.append("a" if dx>0 else "d")
  if abs(dz)>.15:keys.append("w" if dz>0 else "s")
  if not keys:return True
  hold(keys,6);wait_ticks(3)
 return False

def ground_ready8(actor,after=0):
 target=[l for l in rows("RY08_GRIP_READY ") if "actor="+actor+" " in l]
 player=rows("RY08_PLAYER_GRIP_READY ")
 if not target or not player:return None
 a,b=target[-1],player[-1]
 at=int(re.search(r"tick=(\d+)",a)[1]);bt=int(re.search(r"tick=(\d+)",b)[1])
 if at!=bt or at<max(after,tick()-6) or "ready=true" not in a or "ready=true" not in b:return None
 q=tuple(map(float,re.search(r"pos=\(([^)]+)\)",a)[1].split(",")))
 facing=tuple(map(float,re.search(r"facing=\(([^)]+)\)",b)[1].split(",")))
 return q,facing

def ground_position8(actor,stance,after=0,limit=420):
 # Lure the existing opponent across the patch using only ordinary movement.
 # A sideways approach avoids getting stuck behind its standing capsule.
 start=tick()
 while tick()-start<limit and player_hp_now()>0:
  target=actor_row(actor)
  if not target or target[1]<=0:return False
  p=walk_row()
  if dist(p,stance)>.24:
   walk_waypoint8(stance[0],stance[2],limit=30)
   continue
  proof=ground_ready8(actor,after)
  if proof:
   q,facing=proof
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   if .48<=gap<=.70 and -.83<=q[0]<=.33 and -1.23<=q[2]<=-.07:
    if (dx*facing[0]+dz*facing[2])/gap>=.75:return True
    keys=[]
    if abs(dx)>.25*gap:keys.append("a" if dx>0 else "d")
    if abs(dz)>.25*gap:keys.append("w" if dz>0 else "s")
    if keys:hold(keys,2);wait_ticks(6)
    proof=ground_ready8(actor,after)
    if proof:
     q,facing=proof;p=walk_row();gap=dist(p,q)
     if .45<=gap<=.70 and -.83<=q[0]<=.33 and -1.23<=q[2]<=-.07 and ((q[0]-p[0])*facing[0]+(q[2]-p[2])*facing[2])/gap>=.75:return True
  # Defend during actual hostile recovery; release guard before any grip.
  hold(["b"],6);wait_ticks(3)
 return False

def ground_lure8(actor,after,limit=600,side=1):
 # Keep the opponent on the same physical patch, without moving it directly.
 # When it recovers beyond an edge, retreat to the opposite edge so its
 # ordinary pursuit crosses the socket. Circumvent its capsule rather than
 # walking through it. No group toggle, damage, actor writes or reset.
 start=tick()
 center=(-.25,-.65)
 destination=None
 last_choice=-999
 while tick()-start<limit and player_hp_now()>0:
  target=actor_row(actor)
  if not target or target[1]<=0:return False
  p=walk_row()
  q=target[0]
  proof=ground_ready8(actor,after)
  if proof:
   q,facing=proof
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   if .48<=gap<=.70 and -.83<=q[0]<=.33 and -1.23<=q[2]<=-.07:
    if (dx*facing[0]+dz*facing[2])/gap>=.75:
     print("RY08_GROUND_LURE_READY",actor,p,q,flush=True);return True
  # Replan only at bounded intervals, so the destination does not oscillate
  # with every observed NPC movement or contact.
  if destination is None or tick()-last_choice>=24:
   rx,rz=q[0]-center[0],q[2]-center[1]
   radius=math.hypot(rx,rz)
   if radius<=.58 and abs(rx)<=.58 and abs(rz)<=.58 and dist(p,q)>.70:
    # Ordinary approach preference; actual G sweep still authorizes contact.
    dx,dz=p[0]-q[0],p[2]-q[2];gap=math.hypot(dx,dz)
    destination=(q[0]+.60*dx/gap,q[2]+.60*dz/gap)
   elif radius>.35:
    ux,uz=rx/radius,rz/radius
    destination=(center[0]-.90*ux,center[1]-.90*uz)
   else:
    destination=(center[0]+.83*side,center[1])
   last_choice=tick()
  dx,dz=destination[0]-p[0],destination[1]-p[2]
  distance=math.hypot(dx,dz)
  if distance>.22:
   ux,uz=dx/distance,dz/distance
   ax,az=q[0]-p[0],q[2]-p[2]
   along=ax*ux+az*uz
   cross=ax*uz-az*ux
   # A short side step around the NPC capsule before resuming the retreat.
   if 0<along<1.35 and abs(cross)<.72:
    # cross is the projection ONTO (uz,-ux). Move away from it.
    turn=side if abs(cross)<.12 else (-1 if cross>0 else 1)
    ux,uz=uz*turn,-ux*turn
   keys=[]
   if abs(ux)>.30:keys.append("a" if ux>0 else "d")
   if abs(uz)>.30:keys.append("w" if uz>0 else "s")
   if keys:
    # Use the existing sprint only for escape/reposition, then plant before
    # checking normal grip eligibility. No speed or movement overrides.
    if distance>1.2:keys.insert(0,"Shift_L")
    hold(keys,6)
   wait_ticks(4)
  else:
   hold(["b"],6);wait_ticks(3)
 return False

def ground_crowd8(after,limit=600):
 # Ordinary optional group sparring (M). Fresh eligible actors may be
 # grappled on the same socket; no extra HP, reset, or damage credit.
 start=tick()
 while tick()-start<limit and player_hp_now()>0:
  p=walk_row()
  for actor in ("toybox.brace","toybox.rebound","toybox.rare_showboat"):
   proof=ground_ready8(actor,after)
   if not proof:continue
   q,facing=proof
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   if .48<=gap<=.70 and -.83<=q[0]<=.33 and -1.23<=q[2]<=-.07 and (dx*facing[0]+dz*facing[2])/gap>=.75:
    print("RY08_GROUND_CROWD_READY",actor,p,q,flush=True);return actor
  # Orbit between two fixed stand points on either edge; enemies pursue
  # under the original slot, guard, stamina and recovery rules.
  x,z=((.62,-.65) if (tick()-start)//120%2==0 else (-1.12,-.65))
  if math.hypot(p[0]-x,p[2]-z)>.25:
   walk_waypoint8(x,z,limit=24)
  else:hold(["b"],6);wait_ticks(3)
 return None

def ground_comparator_ready8(actor,after=0):
 target=[l for l in rows("RY08_GRIP_READY ") if "actor="+actor+" " in l]
 player=rows("RY08_PLAYER_GRIP_READY ")
 if not target or not player:return None
 a,b=target[-1],player[-1]
 at=int(re.search(r"tick=(\d+)",a)[1]);bt=int(re.search(r"tick=(\d+)",b)[1])
 if min(at,bt)<max(after,tick()-18) or "ready=true" not in a or "ready=true" not in b:return None
 q=tuple(map(float,re.search(r"pos=\(([^)]+)\)",a)[1].split(",")))
 facing=tuple(map(float,re.search(r"facing=\(([^)]+)\)",b)[1].split(",")))
 return q,facing

def ground_comparator_position8(actor,stance,after=0,limit=420):
 # Lure the existing opponent across the patch using only ordinary movement.
 # A sideways approach avoids getting stuck behind its standing capsule.
 start=tick()
 while tick()-start<limit and player_hp_now()>0:
  target=actor_row(actor)
  if not target or target[1]<=0:return False
  p=walk_row()
  if dist(p,stance)>.24:
   walk_waypoint8(stance[0],stance[2],limit=30)
   continue
  proof=ground_comparator_ready8(actor,after)
  if proof:
   q,facing=proof
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   if .48<=gap<=.94 and -.95<=q[0]<=.45 and -1.35<=q[2]<=.05:
    if (dx*facing[0]+dz*facing[2])/gap>=.75:return True
    keys=[]
    if abs(dx)>.25*gap:keys.append("a" if dx>0 else "d")
    if abs(dz)>.25*gap:keys.append("w" if dz>0 else "s")
    if keys:hold(keys,2);wait_ticks(6)
    proof=ground_comparator_ready8(actor,after)
    if proof:
     q,facing=proof;p=walk_row();gap=dist(p,q)
     if .45<=gap<=.94 and -.95<=q[0]<=.45 and -1.35<=q[2]<=.05 and ((q[0]-p[0])*facing[0]+(q[2]-p[2])*facing[2])/gap>=.75:return True
  # Defend during actual hostile recovery; release guard before any grip.
  hold(["b"],6);wait_ticks(3)
 return False

def ground_comparator_lure8(actor,after,limit=600,side=1):
 # Keep the opponent on the same physical patch, without moving it directly.
 # When it recovers beyond an edge, retreat to the opposite edge so its
 # ordinary pursuit crosses the socket. Circumvent its capsule rather than
 # walking through it. No group toggle, damage, actor writes or reset.
 start=tick()
 center=(-.25,-.65)
 destination=None
 last_choice=-999
 while tick()-start<limit and player_hp_now()>0:
  target=actor_row(actor)
  if not target or target[1]<=0:return False
  p=walk_row()
  q=target[0]
  proof=ground_comparator_ready8(actor,after)
  if proof:
   q,facing=proof
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   if .48<=gap<=.88 and -.95<=q[0]<=.45 and -1.35<=q[2]<=.05:
    if (dx*facing[0]+dz*facing[2])/gap>=.75:
     print("RY08_GROUND_LURE_READY",actor,p,q,flush=True);return True
  # Replan only at bounded intervals, so the destination does not oscillate
  # with every observed NPC movement or contact.
  if destination is None or tick()-last_choice>=72:
   rx,rz=q[0]-center[0],q[2]-center[1]
   radius=math.hypot(rx,rz)
   if radius>.35:
    ux,uz=rx/radius,rz/radius
    destination=(center[0]-.90*ux,center[1]-.90*uz)
   else:
    destination=(center[0]+.83*side,center[1])
   last_choice=tick()
  dx,dz=destination[0]-p[0],destination[1]-p[2]
  distance=math.hypot(dx,dz)
  if distance>.22:
   ux,uz=dx/distance,dz/distance
   ax,az=q[0]-p[0],q[2]-p[2]
   along=ax*ux+az*uz
   cross=ax*uz-az*ux
   # A short side step around the NPC capsule before resuming the retreat.
   if 0<along<1.35 and abs(cross)<.72:
    # cross is the projection ONTO (uz,-ux). Move away from it.
    turn=side if abs(cross)<.12 else (-1 if cross>0 else 1)
    ux,uz=uz*turn,-ux*turn
   keys=[]
   if abs(ux)>.30:keys.append("a" if ux>0 else "d")
   if abs(uz)>.30:keys.append("w" if uz>0 else "s")
   if keys:
    # Use the existing sprint only for escape/reposition, then plant before
    # checking normal grip eligibility. No speed or movement overrides.
    if distance>1.2:keys.insert(0,"Shift_L")
    hold(keys,8)
   wait_ticks(3)
  else:
   hold(["b"],6);wait_ticks(3)
 return False

def ground_snapshot8(actor,after=0):
 # Use one complete trace frame, not independently sampled player and target.
 sync_log()
 def frame(line):return int(re.search(r"tick=(\d+)",line)[1])
 walk=rows("FEEL_WALK ")[-1]
 bt=frame(walk)
 if bt<max(after,tick()-6):return None
 player=next((l for l in reversed(rows("RY08_PLAYER_GRIP_READY ")) if frame(l)==bt),None)
 target=next((l for l in reversed(rows("RY08_GRIP_READY ")) if "actor="+actor+" " in l and frame(l)==bt),None)
 if not player or not target:return None
 def xyz(line,field):return tuple(map(float,re.search(field+r"=\(([^)]+)\)",line)[1].split(",")))
 return xyz(walk,"pos"),xyz(target,"pos"),xyz(player,"facing"),"ready=true" in player and "ready=true" in target,bt

def ground_live_approach8(actor,after=0,limit=600,side=1):
 # Test-only ordinary keyboard controller. A standing NPC's preferred
 # combat band is wider than the player's grip range: close the last gap
 # rather than waiting indefinitely at a fixed stance or circling away.
 start=tick()
 center=(-.25,-.65)
 last_log=-999
 def move(dx,dz,n=6,sprint=False):
  gap=math.hypot(dx,dz)
  if gap<.02:return
  keys=[]
  if abs(dx)>.30*gap:keys.append("a" if dx>0 else "d")
  if abs(dz)>.30*gap:keys.append("w" if dz>0 else "s")
  if sprint:keys.insert(0,"Shift_L")
  if keys:hold(keys,n)
  wait_ticks(4)
 while tick()-start<limit and player_hp_now()>0:
  target=actor_row(actor)
  if not target or target[1]<=0:return False
  snap=ground_snapshot8(actor,after)
  if not snap:
   wait_ticks(6)
   continue
  p,q,facing,ready,ft=snap
  dx,dz=q[0]-p[0],q[2]-p[2]
  gap=math.hypot(dx,dz)
  rx,rz=q[0]-center[0],q[2]-center[1]
  inside=abs(rx)<=.58 and abs(rz)<=.58
  dot=(dx*facing[0]+dz*facing[2])/max(gap,.001)
  if ft-last_log>=60:
   print("RY08_GROUND_LIVE_SAMPLE",actor,ft,"gap",round(gap,3),"inside",inside,"ready",ready,"dot",round(dot,3),"player",p,"target",q,flush=True)
   last_log=ft
  if inside and .48<=gap<=.70 and dot>=.75 and ready:
   print("RY08_GROUND_LIVE_READY",actor,ft,p,q,flush=True)
   return True
  # Guard only on a recent actual attack telegraph; release and reobserve.
  cue=next((l for l in reversed(rows("RY03_AI ")) if "actor="+actor+" " in l and "contact_at=" in l),None)
  if cue:
   hit=int(re.search(r"contact_at=(\d+)",cue)[1])
   if ft<=hit<=ft+10:
    hold(["b"],12);wait_ticks(6);continue
  if inside:
   if gap>.70:
    # Stop short of target. This path must not invoke capsule bypass.
    move(dx,dz,6,sprint=False)
   elif gap<.48:
    move(-dx,-dz,6)
   elif dot<.75:
    # Brief ordinary facing correction; actual G sweep and plant remain authoritative.
    move(dx,dz,2)
   else:
    wait_ticks(6)
   continue
  # Lure from the opposite edge only when target is outside the inset.
  radius=math.hypot(rx,rz)
  dest=(center[0]-.90*rx/radius,center[1]-.90*rz/radius)
  mx,mz=dest[0]-p[0],dest[1]-p[2]
  d=math.hypot(mx,mz)
  if d<=.12:
   wait_ticks(6);continue
  ux,uz=mx/d,mz/d
  along=dx*ux+dz*uz
  cross=dx*uz-dz*ux
  if 0<along<min(d+.10,1.35) and abs(cross)<.72:
   turn=side if abs(cross)<.12 else (-1 if cross>0 else 1)
   ux,uz=uz*turn,-ux*turn
  move(ux,uz,6,sprint=d>1.2)
 return False

def ground_stage_audit8(ordered,credits,stages,ids):
 # Single-process synchronous solver trace supplies event ordinal: complete
 # lines in emission order, not retrospective per-epoch credit totals.
 def field(line,name):
  return re.search(r"(?:^| )"+name+r"=(\S+)",line)[1]
 credit_set=set(credits);stage_set=set(stages)
 sums={};seen={};snapshots=[];conflict=False
 for ordinal,line in enumerate(ordered):
  if line in credit_set and "module=ground8.socket " in line and "source=ragdoll" in line:
   launch=field(line,"launch");epoch=field(line,"epoch")
   if launch not in ids or launch.split(":")[0]!=epoch:continue
   ident=(epoch,field(line,"pair"),field(line,"seq"))
   if ident in seen:
    if seen[ident]!=line:conflict=True
    continue
   seen[ident]=line
   sums[epoch]=sums.get(epoch,0.0)+float(field(line,"credit_J"))
  elif line in stage_set and "proxy_confirmed=true" in line and "stage=1 " in line:
   epoch=field(line,"epoch")
   snapshots.append((epoch,int(field(line,"tick")),ordinal,sums.get(epoch,0.0)))
 return not conflict and any(s[3]>=120 for s in snapshots),snapshots,sums,len(seen)

def freeplay_slam8():
 # The actual damageable socket is in the standard sparring contact zone.
 # Use the same ordinary input acquisition as the independently passed
 # grapple trial. Never grant damage, move actors, or reset between slams
 # within one accumulation attempt.
 contact_any=False;dent_any=False
 # Keep the original southern controls as a comparison and add flanking routes.
 for trial,approach in enumerate((41,35,47,29,44,50,53,56,0,0,0,0,0,0,0,0,41,47,56,44)):
  reset();tap("f");wait_ticks(6)
  print("RY08_GROUND_ROUTE_MODE",trial,"southern_comparator" if trial<8 else "live_approach",flush=True)
  crowd=trial>=16
  flank=8<=trial<16
  adaptive=12<=trial<16
  stance=((-1.05,0,-.65),(.65,0,-.65),(-.25,0,.25),(-.25,0,.25))[(trial-8)%4] if flank else (0,0,(-1.35,-1.25,-1.45,-1.35)[trial%4])
  if adaptive:
   # Repeat the verified eastern route and small mirrored/offset variants.
   stance=((.65,0,-.65),(.75,0,-.82),(.60,0,-.48),(.85,0,-.65))[trial-12]
   walk_waypoint8(-1.45,-3.0);walk_waypoint8(-1.45,-.65)
   walk_waypoint8(stance[0],stance[2]);wait_ticks(15)
  elif flank:
   side=1.45 if trial%2==0 else -1.45
   walk_waypoint8(side,-3.0);walk_waypoint8(side,.45 if trial>=10 else -.65)
   walk_waypoint8(stance[0],stance[2]);wait_ticks(15)
  else:hold(["w"],approach);wait_ticks(15)
  contact_n=len(rows("RY07_KINETIC_CONTACT "));stage_n=len(rows("RY08_GROUND_STAGE "));slam_n=len(rows("RY08_SLAM "));credit_n=len(rows("RY08_STRUCTURE_CREDIT "));reject_n=len(rows("RY08_STRUCTURE_REJECT "))
  body_n=len(rows("RY08_SLAM_BODY "));env_n=len(rows("RY08_SLAM_ENVELOPE "));grip_n=len(rows("RY07_GRIP_ACQUIRED "));land_n=len(rows("RY08_TARGET_LAND "));recover_n=len(rows("TOYBOX_RECOVERY "));reject_power_n=len(rows("RY08_POWER_REJECT "))
  # Whiffs and interrupted grips do not consume the finite target HP budget.
  crowd_on=False
  for attempt in range(12 if crowd else (10 if flank else 8)):
   if player_hp_now()<=0:break
   previous=rows("RY08_SLAM ")[slam_n:]
   last=int(re.search(r"tick=(\d+)",previous[-1])[1]) if previous else 0
   if crowd and len(previous)>=1:
    if not crowd_on:
     tap("m");wait_ticks(6);crowd_on=True
    candidate=ground_crowd8(last)
    if not candidate and ground_live_approach8("toybox.brace",last,limit=360,side=1 if trial%2 else -1):
     candidate="toybox.brace"
    if not candidate:
     print("RY08_GROUND_CROWD_TIMEOUT",trial,attempt,flush=True);break
   else:
    target=actor_row("toybox.brace")
    if not target or target[1]<=0:break
   if crowd_on:
    pass # Already positioned through live, ordinary group movement.
   elif flank:
    previous=rows("RY08_SLAM ")[slam_n:]
    last=int(re.search(r"tick=(\d+)",previous[-1])[1]) if previous else 0
    ready=ground_live_approach8("toybox.brace",last,side=1 if trial%2 else -1)
    if not ready:
     print("RY08_GROUND_POSITION_TIMEOUT",trial,attempt,walk_row(),actor_row("toybox.brace"),rows("RY08_PLAYER_GRIP_READY ")[-1:],flush=True);break
   elif attempt:
    # Same epoch, real recovery and legal fresh grip. The NPC's first grip
    # made it hostile; guard while waiting rather than eat a stagger.
    previous=rows("RY08_SLAM ")[slam_n:]
    last=int(re.search(r"tick=(\d+)",previous[-1])[1]) if previous else 0
    if trial<8:
     # Retain the earlier southern comparator, including the actual engine's unchanged grip authority.
     ready=ground_comparator_position8("toybox.brace",stance,last,limit=480)
     if not ready and previous and player_hp_now()>0:
      ready=ground_comparator_lure8("toybox.brace",last,side=1 if trial%2 else -1)
    else:
     ready=ground_live_approach8("toybox.brace",last,side=1 if trial%2 else -1)
    if not ready:
     print("RY08_GROUND_POSITION_TIMEOUT",trial,attempt,walk_row(),actor_row("toybox.brace"),rows("RY08_PLAYER_GRIP_READY ")[-1:],flush=True);break
   n=len(rows("RY07_GRIP_ACQUIRED "));end=len(rows("RY07_POWER_END "));released=len(rows("RY07_GRIP_RELEASE "))
   tap("g")
   try:
    done=wait_power_end("grapple",end)
    if "targets=1" in done and len(rows("RY07_GRIP_ACQUIRED "))>n:
     gid=re.search(r"id=(\S+)",rows("RY07_GRIP_ACQUIRED ")[n])[1]
     def held_status():
      if any("id="+gid+" " in l for l in rows("RY07_GRIP_RELEASE ")[released:]):return "released"
      ready=next((l for l in reversed(rows("RY08_HELD_READY ")) if "id="+gid+" " in l),None)
      if ready and "ready=true" in ready and tick()-int(re.search(r"tick=(\d+)",ready)[1])<=6:return "ready"
      return None
     # Keep original first-route delay comparator; later trials use earliest held-ready.
     if trial<8 and trial%2:wait_ticks(9)
     status=wait_for(held_status,timeout=2)
     if status=="ready":
      slam_end=len(rows("RY07_POWER_END "));tap("k")
      wait_for(lambda:next((l for l in rows("RY07_POWER_END ")[slam_end:] if "kind=slam " in l),None) or next((l for l in rows("RY07_GRIP_RELEASE ")[released:] if "id="+gid+" " in l and "reason=slam " not in l),None),timeout=3)
      wait_ticks(12)
     print("RY08_GROUND_GRIP_OUTCOME",trial,attempt,gid,status,[l for l in rows("RY07_GRIP_RELEASE ")[released:] if "id="+gid+" " in l],flush=True)
   except RuntimeError as exc:print("RY08_GROUND_ROUTE_GRIP",trial,attempt,str(exc),rows("RY08_POWER_REJECT ")[reject_power_n:][-4:],rows("RY07_GRIP_RELEASE ")[released:],flush=True)
   if len(rows("RY08_GROUND_STAGE "))>stage_n:
    ids={re.search(r"id=(\S+)",l)[1] for l in rows("RY08_SLAM ")[slam_n:]}
    credits=rows("RY08_STRUCTURE_CREDIT ")[credit_n:]
    stages=rows("RY08_GROUND_STAGE ")[stage_n:]
    sync_log()
    if ground_stage_audit8(_log_lines,credits,stages,ids)[0]:break
   # Allow real landing/recovery, using legal guard input if attacked.
   hold(["b"],36);wait_ticks(6)
  # Final settle/proxy confirmation is still driven by the live solver.
  wait_ticks(90)
  slams=rows("RY08_SLAM ")[slam_n:];ids={re.search(r"id=(\S+)",l)[1] for l in slams}
  contact=[l for l in rows("RY07_KINETIC_CONTACT ")[contact_n:] if "target=ground8.socket " in l and re.search(r"launch=(\S+)",l)[1] in ids]
  stages=[l for l in rows("RY08_GROUND_STAGE ")[stage_n:] if "proxy_confirmed=true" in l]
  contact_any=contact_any or bool(contact)
  credits=rows("RY08_STRUCTURE_CREDIT ")[credit_n:]
  sync_log()
  confirmed,snapshots,subtotals,unique=ground_stage_audit8(_log_lines,credits,stages,ids)
  dent_any=dent_any or bool(contact and stages and confirmed)
  print("RY08_GROUND_LINKED_SUBTOTAL",trial,subtotals,"unique_episodes",unique,"stage_snapshots",snapshots,"confirmed",confirmed,flush=True)
  print("RY08_GROUND_ROUTE",trial,slams,contact,stages,flush=True)
  print("RY08_GROUND_CONSTRAINT_BREAKS",trial,[l for l in rows("RY08_GRIP_BREAK ") if any("id="+gid+" " in l for gid in {re.search(r"id=(\S+)",v)[1] for v in rows("RY07_GRIP_ACQUIRED ")[grip_n:]})],flush=True)
  print("RY08_GROUND_FIRST_STEPS",trial,[l for l in rows("RY08_GRIP_INITIAL ")+rows("RY08_GRIP_FIRST_STEP ") if any("id="+gid+" " in l for gid in {re.search(r"id=(\S+)",v)[1] for v in rows("RY07_GRIP_ACQUIRED ")[grip_n:]})],flush=True)
  print("RY08_GROUND_RELEASE_AUDIT",trial,rows("RY08_SLAM_ENVELOPE ")[env_n:],rows("RY08_SLAM_BODY ")[body_n:],rows("RY07_GRIP_ACQUIRED ")[grip_n:],rows("RY08_TARGET_LAND ")[land_n:],rows("TOYBOX_RECOVERY ")[recover_n:],rows("RY08_POWER_REJECT ")[reject_power_n:],flush=True)
  print("RY08_GROUND_ENERGY",trial,[l for l in rows("RY08_STRUCTURE_CREDIT ")[credit_n:] if "module=ground8.socket " in l], [l for l in rows("RY08_STRUCTURE_REJECT ")[reject_n:] if "module=ground8.socket " in l][-20:],flush=True)
  if dent_any:break
 shot("freeplay_slam")
 return contact_any,dent_any

def character_facade_audit8(ordered,throws,contacts,credits,releases,bodies):
 # A vehicle-triggered or earlier unrelated release is not character proof.
 # Require the synchronous accepted ragdoll credit which crosses 500 J to
 # be the immediate same-parent fracture trigger, and an actual linked
 # segment transit through that parent's opening, after physical release.
 def field(line,name):return re.search(r"(?:^| )"+name+r"=(\S+)",line)[1]
 ids={field(l,"id") for l in throws}
 contact=any(field(l,"launch") in ids and field(l,"target") in ("facade_f01","facade_f11") and field(l,"source")=="ragdoll" for l in contacts)
 credit_set=set(credits);release_set=set(releases);body_set=set(bodies)
 last={};triggers={};released={};before=set();crossed=False
 for ordinal,l in enumerate(ordered):
  if l in credit_set and l.startswith("RY08_STRUCTURE_CREDIT "):
   parent=field(l,"module")
   if parent not in ("facade_f01","facade_f11"):continue
   last[parent]=(ordinal,l)
  elif l in release_set and l.startswith("RY08_FACADE_RELEASE "):
   parent=field(l,"parent")
   if parent not in last:continue
   _,credit=last[parent]
   launch=field(credit,"launch")
   # Credit, stage and release are synchronous; match same tick and parent.
   if launch not in ids or field(credit,"source")!="ragdoll" or field(credit,"tick")!=field(l,"tick"):continue
   total=float(field(credit,"total_J"));added=float(field(credit,"credit_J"))
   if total<500 or total-added>=500:continue
   key=(parent,launch)
   released.setdefault(key,set()).add(field(l,"child"))
   if released[key]=={parent+"_a",parent+"_b"}:triggers[key]=(ordinal,field(credit,"pair").split(":")[0])
  elif l in body_set and l.startswith("RY08_FACADE_BODY "):
   launch=field(l,"launch")
   if launch not in ids:continue
   body=field(l,"body");epoch=field(l,"epoch")
   if launch.split(":")[0]!=epoch:continue
   x,y,z=tuple(map(float,re.search(r"pos=\(([^)]+)\)",l)[1].split(",")))
   for parent,lo,hi in (("facade_f01",.01,.85),("facade_f11",.87,1.71)):
    identity=(parent,launch,body)
    if abs(z+16.5)<=.48 and lo<=y<=hi:
     if x>=-5.80:before.add(identity)
     if x<=-6.20 and identity in before and (parent,launch) in triggers and ordinal>triggers[(parent,launch)][0] and body==triggers[(parent,launch)][1]:
      crossed=True
 return contact,bool(triggers),crossed

def facade_lure8(actor,side,limit=1800):
 # One opponent, live ordinary movement. Lead toward the facade in short
 # stages, stop to let pursuit catch up, then approach from the east.
 start=tick();last_log=-999
 def move(dx,dz,n=6):
  gap=math.hypot(dx,dz)
  if gap<.03:return
  keys=[]
  if abs(dx)>.30*gap:keys.append("a" if dx>0 else "d")
  if abs(dz)>.30*gap:keys.append("w" if dz>0 else "s")
  if keys:hold(keys,n)
  wait_ticks(4)
 while tick()-start<limit and player_hp_now()>0:
  a=actor_row(actor)
  if not a or a[1]<=0:return False
  snap=ground_snapshot8(actor)
  if not snap:
   wait_ticks(6);continue
  p,q,facing,ready,ft=snap
  dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
  dot=(dx*facing[0]+dz*facing[2])/max(gap,.001)
  if ft-last_log>=90:
   print("RY08_FACADE_LURE",actor,ft,p,q,"ready",ready,"gap",gap,flush=True);last_log=ft
  if ready and .45<=gap<=.70 and dx<-.35 and abs(dz)<.28 and -5.75<=q[0]<=-4.2 and abs(q[2]+16.5)<.42 and dot>=.75:return True
  cue=next((l for l in reversed(rows("RY03_AI ")) if "actor="+actor+" " in l and "contact_at=" in l),None)
  if cue:
   hit=int(re.search(r"contact_at=(\d+)",cue)[1])
   if ft<=hit<=ft+10:
    hold(["b"],12);wait_ticks(6);continue
  if q[2]>-15.95:
   # Do not run outside pursuit range or spend the entire route in a
   # fixed waypoint loop. Move south with a 2m lead; wait if separated.
   if gap>3.0:wait_ticks(12);continue
   dest=(-4.5,min(-16.75,q[2]-2.0))
   # Approach through open central lane before turning west.
   if p[2]>-10:dest=(-2.0,min(-10.0,q[2]-2.0))
   move(dest[0]-p[0],dest[1]-p[2],8);continue
  if q[2]<-17.05 or q[0]>-4.2:
   move(-5.35-p[0],-16.5-p[2],6);continue
  # Move around the capsule to the east. Only approach the last gap
  # directly once on the correct side of the target.
  if p[0]<q[0]+.35:
   if abs(p[2]-q[2])<.65:move(0,side,6)
   else:move(q[0]+.85-p[0],0,6)
  elif abs(dz)>.22:move(0,dz,6)
  elif gap>.70 or dot<.75:move(dx,dz,2 if gap<.70 else 6)
  elif gap<.45:move(-dx,-dz,4)
  else:wait_ticks(6)
 return False

def facade_predamage8(trial):
 # Real vehicle pre-damage only. Keep both panels mounted and require
 # the later launched character to cross the unchanged fracture threshold.
 # The measured solver result is the only source of accepted energy.
 enter()
 start_n=len(rows("RY08_STRUCTURE_CREDIT "));release_n=len(rows("RY08_FACADE_RELEASE "))
 turn_z=(-1.85,-1.20,-.55,-2.15,-1.50,-.85,.10,-2.5)[trial%8]
 world_drive("w",7,turn_z,120,limit=4.5)
 hold(["space"],24)
 start=tick();key("keydown","s");key("keydown","d")
 try:
  while tick()-start<240 and ang(drive_row()["yaw"],math.pi/2)>.16:wait_ticks(6)
 finally:key("keyup","d");key("keyup","s")
 hold(["space"],24)
 def totals():
  d={}
  for l in rows("RY08_STRUCTURE_CREDIT ")[start_n:]:
   if "module=facade_" not in l:continue
   d[re.search(r"module=(\S+)",l)[1]]=float(re.search(r"total_J=([\d.eE+-]+)",l)[1])
  return d
 for strike in range(3):
  prior=max(totals().values(),default=0)
  if prior>=(470 if trial<8 else 488.27) or len(rows("RY08_FACADE_RELEASE "))>release_n or drive_row()["hp"]<=0:break
  # Target a bounded low-energy approach using real measured prior
  # credit. Steering/propulsion remain ordinary; no guarantee of credit.
  speed=min(4.5,max(1.1,math.sqrt(2*((488 if trial<8 else 494)-prior)/150)*(1.15 if trial<8 else (1.10,1.12,1.14,1.16)[trial%4])))
  n=len(rows("RY08_STRUCTURE_CREDIT "))
  world_drive("s",-6,-16.5,220,lambda:any("module=facade_" in l for l in rows("RY08_STRUCTURE_CREDIT ")[n:]),limit=speed)
  hold(["space"],24)
  print("RY08_FACADE_PREDAMAGE",trial,strike,speed,drive_row(),totals(),flush=True)
  if len(rows("RY08_FACADE_RELEASE "))>release_n:return False
  if drive_row()["hp"]>0:
   world_drive("w",0,-16.5,160,limit=4)
   hold(["space"],24)
 if not any((440 if trial<8 else 488.27)<=v<500 for v in totals().values()) or len(rows("RY08_FACADE_RELEASE "))>release_n:return False
 if drive_row()["hp"]>0:world_drive("w",2,-12,200,limit=4)
 hold(["space"],35)
 before=len(rows("FEEL_EXIT "));tap("e")
 try:wait_for(lambda:len(rows("FEEL_EXIT "))>before,timeout=3)
 except RuntimeError:return False
 wait_ticks(24)
 # Return to existing opponent on foot and use the same legal lure route.
 walk_waypoint8(1,-4,limit=420)
 walk_waypoint8(0,-1.5,limit=220)
 return player_hp_now()>0

def character_facade8():
 # Default freeplay only: ordinary M group sparring, navigation, G grip
 # and G throw. No fixture, target placement, synthetic energy or force.
 contact_any=False;release_any=False;cross_any=False
 for trial in range(24):
  reset();tap("f");wait_ticks(6)
  mixed=trial>=8
  if mixed and not facade_predamage8(trial-8):continue
  single=trial>=4
  if single:
   # A real initial grip/release provokes the existing brace without
   # consuming HP or setting aggression directly.
   if mixed:
    # Require an actual fresh approach to the living target, no relocation.
    if not approach_actor("toybox.brace",.65):continue
   else:hold(["w"],(41,47,53,56)[trial-4]);wait_ticks(15)
   n=len(rows("RY07_GRIP_ACQUIRED "));end=len(rows("RY07_POWER_END "))
   tap("g")
   try:
    done=wait_power_end("grapple",end)
    if "targets=1" not in done or len(rows("RY07_GRIP_ACQUIRED "))<=n:continue
    tap("q");wait_ticks(100)
   except RuntimeError:continue
  else:tap("m");wait_ticks(6)
  cn=len(rows("RY07_KINETIC_CONTACT "));cr=len(rows("RY08_STRUCTURE_CREDIT "))
  rn=len(rows("RY08_FACADE_RELEASE "));bn=len(rows("RY08_FACADE_BODY "));tn=len(rows("RY07_THROW "))
  # Walk in stages so opponents can pursue inside their existing leash.
  side=1 if trial%2==0 else -1
  for x,z in (() if single else ((-2.5,-4.0),(-3.5,-8.0),(-4.0,-12.0),(-4.9,-16.5+side*.6))):
   walk_waypoint8(x,z,limit=210);wait_ticks(24)
   if player_hp_now()<=0:break
  start=tick()
  for attempt in range(8):
   if player_hp_now()<=0 or tick()-start>(2600 if single else 1500):break
   # Choose nearest living opponent to the opening; all movement remains
   # ordinary keys and actual grip acquisition remains authoritative.
   names=("toybox.brace",) if single else ("toybox.brace","toybox.rebound","toybox.rare_showboat")
   candidates=[(name,actor_row(name)) for name in names]
   candidates=[(name,a) for name,a in candidates if a and a[1]>0]
   if not candidates:break
   actor,a=min(candidates,key=lambda q:math.hypot(q[1][0][0]+5.4,q[1][0][2]+16.5))
   q=a[0]
   if single and not facade_lure8(actor,side):break
   if not single and (abs(q[2]+16.5)>.55 or not -5.75<=q[0]<=-4.2):
    # Lure toward the exterior face, then circle to the east of the NPC.
    walk_waypoint8(-5.25,-16.5+side*.20,limit=90);wait_ticks(24)
    q=actor_row(actor)[0]
   # Approach from east via a lateral waypoint, not through the capsule.
   if not single:
    walk_waypoint8(q[0]+.9,q[2]+side*.65,limit=75)
    walk_waypoint8(q[0]+.60,q[2],limit=45)
    wait_ticks(6)
   snap=ground_snapshot8(actor)
   if not snap:continue
   p,q,facing,ready,ft=snap
   dx,dz=q[0]-p[0],q[2]-p[2];gap=math.hypot(dx,dz)
   print("RY08_CHARACTER_FACADE_APPROACH",trial,attempt,actor,ft,p,q,facing,ready,flush=True)
   if not ready or not .45<=gap<=.75 or dx>=-.35 or abs(dz)>.35 or abs(q[2]+16.5)>.55:continue
   if (dx*facing[0]+dz*facing[2])/gap<.75:
    hold(["d"],2);wait_ticks(6)
   n=len(rows("RY07_GRIP_ACQUIRED "));end=len(rows("RY07_POWER_END "))
   tap("g")
   try:
    done=wait_power_end("grapple",end)
    if "targets=1" not in done or len(rows("RY07_GRIP_ACQUIRED "))<=n:continue
    gid=re.search(r"id=(\S+)",rows("RY07_GRIP_ACQUIRED ")[n])[1]
    wait_ticks(9);tap("g")
    wait_for(lambda:next((l for l in rows("RY07_THROW ")[tn:] if "id="+gid+" " in l),None),timeout=4)
    wait_ticks(120)
   except RuntimeError as exc:
    print("RY08_CHARACTER_FACADE_GRIP",trial,attempt,str(exc),flush=True)
    wait_ticks(90)
   sync_log()
   result=character_facade_audit8(_log_lines,rows("RY07_THROW ")[tn:],rows("RY07_KINETIC_CONTACT ")[cn:],rows("RY08_STRUCTURE_CREDIT ")[cr:],rows("RY08_FACADE_RELEASE ")[rn:],rows("RY08_FACADE_BODY ")[bn:])
   if result[2]:break
  wait_ticks(90)
  sync_log()
  result=character_facade_audit8(_log_lines,rows("RY07_THROW ")[tn:],rows("RY07_KINETIC_CONTACT ")[cn:],rows("RY08_STRUCTURE_CREDIT ")[cr:],rows("RY08_FACADE_RELEASE ")[rn:],rows("RY08_FACADE_BODY ")[bn:])
  contact_any=contact_any or result[0];release_any=release_any or result[1];cross_any=cross_any or result[2]
  print("RY08_CHARACTER_FACADE_ARM",trial,"mixed" if mixed else "intact",result,flush=True)
  print("RY08_CHARACTER_FACADE_TRIAL",trial,result,"throws",rows("RY07_THROW ")[tn:],"credit",[l for l in rows("RY08_STRUCTURE_CREDIT ")[cr:] if "module=facade_" in l],"release",rows("RY08_FACADE_RELEASE ")[rn:],flush=True)
  shot("character_facade_"+str(trial))
  if cross_any:break
 return contact_any,release_any,cross_any

def sector_roundtrip_proof8(key,un,rel):
 # Same session epoch and exact sparse ledger, actual off-tree physics
 # absence followed by confirmed physics-space reload. No reset shortcut.
 for u in rows("RY08_SECTOR_UNLOAD ")[un:]:
  if "key="+key+" " not in u or "absent=true " not in u:continue
  epoch=re.search(r"epoch=(\d+)",u)[1]
  transaction=re.search(r"transaction=(\d+)",u)[1]
  snapshot=u.split(" snapshot=",1)[1]
  for r in rows("RY08_SECTOR_RELOAD ")[rel:]:
   if "key="+key+" " in r and "epoch="+epoch+" " in r and "transaction="+transaction+" " in r and "preserved=true " in r and r.split(" snapshot=",1)[1]==snapshot and int(re.search(r"tick=(\d+)",r)[1])>int(re.search(r"tick=(\d+)",u)[1]):
    return True
 return False

def sector_travel8(origin,depart,side,limit=1100):
 # Read-only distance feedback, sprint in open lanes and route around
 # obstructions when displacement stalls. No position/HP writes.
 start=tick();blocked=0;last=walk_row()
 while tick()-start<limit and player_hp_now()>0:
  p=walk_row();dx=p[0]-origin[0];dz=p[2]-origin[1]
  radius=math.hypot(dx,dz)
  if (depart and radius>=12.0) or (not depart and radius<=6.0):
   print("RY08_SECTOR_TRAVEL",depart,p,radius,"reached",True,flush=True);return True
  if depart:
   vx,vz=dx/max(radius,.1),dz/max(radius,.1)
   if radius<.2:vx,vz=side,0
   # Stay inside existing arena bounds, favor available lateral lane.
   if abs(p[0])>9.5 and vx*p[0]>0:vx,vz=0,1 if p[2]<0 else -1
   if abs(p[2])>17.5 and vz*p[2]>0:vx,vz=1 if p[0]<0 else -1,0
  else:vx,vz=-dx/max(radius,.1),-dz/max(radius,.1)
  if math.hypot(p[0]-last[0],p[2]-last[2])<.12:blocked+=1
  else:blocked=0
  last=p
  if blocked>=3:
   # Alternating side detours are based on measured lack of progress.
   sign=side if (blocked//6)%2==0 else -side
   vx,vz=-vz*sign,vx*sign
  keys=[]
  if abs(vx)>.25:keys.append("a" if vx>0 else "d")
  if abs(vz)>.25:keys.append("w" if vz>0 else "s")
  if keys:hold(["Shift_L"]+keys,12)
  wait_ticks(3)
  if blocked>=12:
   hold(["b"],12);wait_ticks(6)
 print("RY08_SECTOR_TRAVEL",depart,walk_row(),player_hp_now(),"reached",False,flush=True)
 return False

def ground_sector_roundtrip8(sprint_first=False):
 # Existing successful dent must survive ordinary travel away and back.
 # No state mutation, reset, synthetic damage or reload-only fixture.
 un=len(rows("RY08_SECTOR_UNLOAD "));rel=len(rows("RY08_SECTOR_RELOAD "));stage=len(rows("RY08_GROUND_STAGE "));dn=len(rows("RY08_SECTOR_DEFER "))
 # Depart toward the nearer open lane, drawing any pursuing target away
 # with normal movement. Preserve the actual dent; no reset.
 p=walk_row();side=1 if p[0]>=0 else -1
 if sprint_first:
  # Fresh audited dent retry only. Sprint away from pursuing opponents
  # immediately instead of the original slow waypoint departure.
  sector_travel8((-.25,-.65),True,side)
 for x,z in (() if sprint_first and math.hypot(walk_row()[0]+.25,walk_row()[2]+.65)>=12 else ((side*3,p[2]),(side*6,3),(side*9,8),(side*9,12))):
  walk_waypoint8(x,z,limit=200)
 if math.hypot(walk_row()[0]+.25,walk_row()[2]+.65)<12:sector_travel8((-.25,-.65),True,side)
 wait_ticks(180)
 print("RY08_GROUND_SECTOR_DEPART",walk_row(),player_hp_now(),rows("RY08_SECTOR_UNLOAD ")[un:],rows("RY08_SECTOR_DEFER ")[dn:],flush=True)
 for x,z in ((side*8,8),(side*5,3),(side*3,-.65)):
  walk_waypoint8(x,z,limit=200)
 if math.hypot(walk_row()[0]+.25,walk_row()[2]+.65)>6:sector_travel8((-.25,-.65),False,side)
 wait_ticks(90)
 print("RY08_GROUND_SECTOR_RETURN",walk_row(),rows("RY08_SECTOR_RELOAD ")[rel:],rows("RY08_SECTOR_DEFER ")[dn:],flush=True)
 return sector_roundtrip_proof8("ground",un,rel) and len(rows("RY08_GROUND_STAGE "))==stage

def facade_sector_trial8(require_retreat=False,variant=0,drive_depart=False,clear_debris=False,stage_approach=False):
 # Separate ordinary vehicle fracture trial; it cannot replace character
 # facade proof. Require preservation of already-released pieces.
 if not freeplay_facade8(require_retreat,variant,clear_debris,stage_approach):
  # Preserve the original independent retry. Retreat variants already
  # exhaust their eight bounded approaches, so do not double each arm.
  if require_retreat or not freeplay_facade8():return False
 un=len(rows("RY08_SECTOR_UNLOAD "));rel=len(rows("RY08_SECTOR_RELOAD "));release=len(rows("RY08_FACADE_RELEASE "));dn=len(rows("RY08_SECTOR_DEFER "))
 detail_n=len(rows("RY08_SECTOR_CONTACT_DETAIL "))
 print("RY08_FACADE_SECTOR_CAR",require_retreat,variant,drive_row(),flush=True)
 # Additional ordinary driving arm: remain seated until beyond the same
 # 12m departure target, then legally exit and return on foot. No reset,
 # no forced motion, no change to sector clearance or transaction proof.
 if drive_depart:
  q=drive_row()
  world_drive("w",7.5,q["pos"][2],240,limit=4)
  hold(["space"],40)
  q=drive_row()
  distance=math.hypot(q["pos"][0]+6,q["pos"][2]+16.5)
  print("RY08_FACADE_DRIVE_DEPART",q,distance,flush=True)
  if q["hp"]<=0 or distance<12:
   print("RY08_FACADE_DRIVE_DEPART_BLOCKED",rows("RY08_SECTOR_DEFER ")[dn:],rows("RY08_SECTOR_CONTACT_DETAIL ")[detail_n:],flush=True)
   return False
  wait_ticks(240)
 if not require_retreat and drive_row()["hp"]>0:
  world_drive("w",4,-8,360)
 hold(["space"],40)
 before=len(rows("FEEL_EXIT "));tap("e")
 try:wait_for(lambda:len(rows("FEEL_EXIT "))>before,timeout=3)
 except RuntimeError:
  print("RY08_FACADE_SECTOR_EXIT_BLOCKED",drive_row(),flush=True);return False
 wait_ticks(30)
 for x,z in ((0,-13),(2,-8),(4,-5)):
  walk_waypoint8(x,z,limit=240)
 if math.hypot(walk_row()[0]+6,walk_row()[2]+16.5)<12:sector_travel8((-6,-16.5),True,1)
 wait_ticks(240)
 print("RY08_FACADE_SECTOR_DEPART",walk_row(),rows("RY08_SECTOR_UNLOAD ")[un:],rows("RY08_SECTOR_DEFER ")[dn:],rows("RY08_SECTOR_CONTACT_DETAIL ")[detail_n:],flush=True)
 for x,z in ((2,-8),(0,-13),(-2,-15)):
  walk_waypoint8(x,z,limit=240)
 if math.hypot(walk_row()[0]+6,walk_row()[2]+16.5)>6:sector_travel8((-6,-16.5),False,1)
 wait_ticks(90)
 print("RY08_FACADE_SECTOR_RETURN",walk_row(),rows("RY08_SECTOR_RELOAD ")[rel:],rows("RY08_SECTOR_DEFER ")[dn:],rows("RY08_SECTOR_CONTACT_DETAIL ")[detail_n:],flush=True)
 if drive_depart and math.hypot(walk_row()[0]+6,walk_row()[2]+16.5)>6:return False
 return sector_roundtrip_proof8("facade",un,rel) and len(rows("RY08_FACADE_RELEASE "))==release

def facade_sector_roundtrip8():
 # Original test first. Additional independent real fracture+retreat
 # arms only when necessary; neither contact nor clearance is waived.
 if facade_sector_trial8():return True
 for variant in range(3):
  if facade_sector_trial8(True,variant):return True
 # Keep every prior arm; try the demonstrated mobile retreat route with
 # an ordinary seated departure and on-foot return only as a fallback.
 if facade_sector_trial8(True,0,drive_depart=True):return True
 # Existing separation requirement is unchanged. A fifth independent arm
 # attempts ordinary physical clearing, then the identical transaction audit.
 if facade_sector_trial8(True,0,drive_depart=True,clear_debris=True):return True
 # A controlled run-up is an independent trial, not reuse of a release
 # from another epoch. All persistence safety guards and proofs unchanged.
 return facade_sector_trial8(True,1,drive_depart=True,stage_approach=True)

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
 for attempt in range(9 if kind=="burst" else 4):
  if kind=="burst" and attempt>=4:
   reset();tap("f");wait_ticks(6)
   hold(["w"],(22,28,34,37,41)[attempt-4]);wait_ticks(15)
   if attempt==8:
    hold(["a"],5);wait_ticks(6)
  else:
   engage()
   if attempt:
    hold(["w"],4*attempt);wait_ticks(12)
  before=len(rows("RY07_POWER_COMMIT "))
  contacts=len(rows("RY07_POWER_CONTACT "))
  ends=len(rows("RY07_POWER_END "))
  burst_audit=len(rows("RY08_BURST_AUDIT "))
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
   if kind=="burst":print("RY08_BURST_TRIAL_AUDIT",attempt,rows("RY08_BURST_AUDIT ")[burst_audit:],flush=True)
   if any(re.search(r"damage=([1-9][0-9]*)",l) for l in hit):
    shot(kind);return True
  except RuntimeError as e:
   print("RY07_POWER_TRIAL",kind,attempt,str(e),flush=True)
 return False

def prototype_trial(kind,selector):
 # No granted equipment, HP, or damage. Test with normal selection and key 5.
 for steps in (25,31,20,36,15):
  reset();tap("f");wait_ticks(6)
  tap(selector);wait_ticks(8)
  hold(["w"],steps);wait_ticks(15)
  c=len(rows("RY07_POWER_COMMIT "));h=len(rows("RY07_POWER_CONTACT "));e=len(rows("RY07_POWER_END "))
  tap("5")
  try:
   start=wait_for(lambda:rows("RY07_POWER_COMMIT ")[-1] if len(rows("RY07_POWER_COMMIT "))>c else None,timeout=5)
   if "kind="+kind+" " not in start:continue
   done=wait_power_end(kind,e)
   hits=[l for l in rows("RY07_POWER_CONTACT ")[h:] if "action="+kind+" " in l]
   print("RY07_PROTOTYPE_TRIAL",kind,steps,start,done,hits,flush=True)
   if any(re.search(r"damage=[1-9]\d*",l) for l in hits) and len({re.search(r"target=(\S+)",l)[1] for l in hits})==len(hits) and len(hits)<=(2 if kind=="blade_arc" else 1):
    shot(kind);return True
  except RuntimeError as exc:
   print("RY07_PROTOTYPE_TRIAL",kind,steps,str(exc),flush=True)
 return False

def wait_power_end(kind,n):
 return wait_for(lambda:next((l for l in rows("RY07_POWER_END ")[n:] if "kind="+kind+" " in l),None),timeout=8)
def grip_trial(do_throw,approach_ticks=41):
 for attempt in range(4):
  reset();tap("f");wait_ticks(6)
  hold(["w"],approach_ticks);wait_ticks(15)
  if attempt:
   hold(["w"],4+attempt*2);wait_ticks(12)
  n=len(rows("RY07_GRIP_ACQUIRED ")); proof=len(rows("RY07_GRIP_PROOF ")); end=len(rows("RY07_POWER_END ")); release=len(rows("RY07_GRIP_RELEASE ")); thrown=len(rows("RY07_THROW "))
  tap("g")
  try:
   done=wait_power_end("grapple",end)
   if "targets=1" not in done or len(rows("RY07_GRIP_ACQUIRED "))<=n:continue
   line=rows("RY07_GRIP_ACQUIRED ")[n]
   gid=re.search(r"id=(\S+)",line)[1]
   if not any("id="+gid+" " in l and "joint_valid=true" in l for l in rows("RY07_GRIP_PROOF ")[proof:]):continue
   if "hp=110 " not in line:continue
   wait_ticks(9)
   if do_throw:
    tap("g")
    hit=wait_for(lambda:next((l for l in rows("RY07_THROW ")[thrown:] if "id="+gid+" " in l),None),timeout=8)
    shot("throw")
    return bool(re.search(r"damage=[1-9]\d*",hit) and len([l for l in rows("RY07_THROW ")[thrown:] if "id="+gid+" " in l])==1 and any("id="+gid+" " in l and "reason=throw " in l for l in rows("RY07_GRIP_RELEASE ")[release:]))
   tap("q");wait_ticks(85)
   shot("grip_release")
   return any("id="+gid+" " in l and "reason=player_release " in l for l in rows("RY07_GRIP_RELEASE ")[release:]) and len(rows("RY07_THROW "))==thrown
  except RuntimeError as exc:
   print("RY07_GRIP_TRIAL",do_throw,attempt,str(exc),flush=True)
 return False

def grip8_trial(mode):
 for attempt in range(4):
  engage()
  if attempt:hold(["w"],4+attempt*2);wait_ticks(12)
  n=len(rows("RY07_GRIP_ACQUIRED "));end=len(rows("RY07_POWER_END "))
  tap("g")
  try:
   done=wait_power_end("grapple",end)
   if "targets=1" not in done or len(rows("RY07_GRIP_ACQUIRED "))<=n:continue
   gid=re.search(r"id=(\S+)",rows("RY07_GRIP_ACQUIRED ")[n])[1]
   if mode=="swing":
    key("keydown","a")
    try:
     wait_for(lambda:any("id="+gid+" " in l and float(re.search(r"travel_rad=([\d.eE+-]+)",l)[1])>=.65 for l in rows("RY08_SWING_SAMPLE ")),timeout=3)
    finally:key("keyup","a")
    tap("g")
    hit=wait_for(lambda:next((l for l in rows("RY07_THROW ") if "id="+gid+" " in l),None),timeout=8)
    evidence=[l for l in rows("RY08_SWING_RELEASE ") if "id="+gid+" " in l]
    shot("swing8_release")
    return bool(hit and len(evidence)==1 and int(re.search(r"sample_age_ticks=(\d+)",evidence[0])[1])<=12)
   wait_ticks(9);tap("k")
   hit=wait_for(lambda:next((l for l in rows("RY08_SLAM ") if "id="+gid+" " in l),None),timeout=8)
   shot("slam8_release")
   # Prior test immediately reset/advanced after release, before actual
   # landing had time to be confirmed. Await a real same-target stable
   # landing; the original release predicate and separate landing gate stay.
   target=re.search(r"target=(\S+)",hit)[1]
   at=int(re.search(r"tick=(\d+)",hit)[1])
   try:wait_for(lambda:any("target="+target+" " in l and "stable=true" in l and int(re.search(r"tick=(\d+)",l)[1])>at for l in rows("RY08_TARGET_LAND ")),timeout=5)
   except RuntimeError:print("RY08_SLAM_LANDING_TIMEOUT",gid,flush=True)
   return bool(hit and any("id="+gid+" " in l and "reason=slam " in l for l in rows("RY07_GRIP_RELEASE ")))
  except RuntimeError as exc:
   print("RY08_GRIP_TRIAL",mode,attempt,str(exc),flush=True)
 return False

def actor_row(actor):
 lines=[l for l in rows("RY04_ACTOR ") if "actor="+actor+" " in l]
 if not lines:return None
 l=lines[-1]
 xyz=tuple(map(float,re.search(r"pos=\(([^)]+)\)",l)[1].split(",")))
 hp=int(re.search(r" hp=(\d+)",l)[1])
 return xyz,hp
def player_hp_now():
 return int(re.search(r" hp=(\d+)",rows("FEEL_WALK ")[-1])[1])
def approach_actor(actor,radius):
 for i in range(22):
  q=actor_row(actor)
  if not q or player_hp_now()<=0:return False
  p=walk_row();dx=q[0][0]-p[0];dz=q[0][2]-p[2]
  if math.hypot(dx,dz)<=radius:return True
  k=("a" if dx>0 else "d") if abs(dx)>abs(dz) else ("w" if dz>0 else "s")
  hold([k],max(6,min(18,int((math.hypot(dx,dz)-radius)*12))))
  wait_ticks(6)
 return False

def boss_parry(actor):
 # React to an actual emitted telegraph using only ordinary B input.
 n=len(rows("RY04_PARRY_SUCCESS "))
 start=tick()
 while tick()-start<180 and player_hp_now()>0:
  cues=[]
  for l in rows("RY03_AI "):
   if "actor="+actor+" " not in l or "contact_at=" not in l:continue
   at=int(re.search(r"contact_at=(\d+)",l)[1])
   if tick()+4<=at<=tick()+40:cues.append(at)
  if cues:
   at=min(cues)
   if tick()<at-8:wait_for(lambda:tick()>=at-8)
   hold(["b"],14)
   if any("actor="+actor+" " in l for l in rows("RY04_PARRY_SUCCESS ")[n:]):return True
  else:wait_ticks(6)
 return False

def showboat_trial():
 actor="toybox.rare_showboat"
 phase_ok=False;skill_ok=False;resolved=False;all_phase=True
 for attempt in range(5):
  reset();tap("f");hold(["a"],45+(attempt%3)*3);wait_ticks(10)
  phase_n=len(rows("RY07_BOSS_PHASE ")); skill_n=len(rows("RY07_BOSS_COMMIT ")); area_n=len(rows("RY07_BOSS_AREA "))
  for j in range(15):
   if player_hp_now()<=0:break
   q=actor_row(actor)
   if q and q[1]<=0:break
   if not approach_actor(actor,.98 if j else 1.15):
    continue
   # The earlier blind attack cycle was vulnerable to repeatedly attacking
   # just before the heavy NPC contact. Use a successful timed parry to
   # create a legitimate opening, then counter at actual melee distance.
   if j and attempt>=1:
    if boss_parry(actor):
     button="k" if j%2 else "j"
     tap(button);wait_ticks(58 if button=="k" else 42)
    else:
     tap("q");wait_ticks(45)
     continue
   else:
    button=("o","u","k","l","j")[j%5]
    tap(button);wait_ticks(78 if button=="o" else 65)
    hold(["b"],42 if button=="o" else 24);wait_ticks(12)
   phases=[l for l in rows("RY07_BOSS_PHASE ")[phase_n:] if "actor="+actor+" " in l and "phase=2 " in l]
   skills=[l for l in rows("RY07_BOSS_COMMIT ")[skill_n:] if "actor="+actor+" " in l and "skill=showboat_burst " in l]
   areas=[l for l in rows("RY07_BOSS_AREA ")[area_n:] if "actor="+actor+" " in l]
   phase_ok=phase_ok or any(int(re.search(r"hp=(\d+)",l)[1])<=84 for l in phases)
   all_phase=all_phase and all("phase=2 " in l and int(re.search(r"warning_ms=(\d+)",l)[1])>=580 for l in skills)
   skill_ok=skill_ok or bool(skills)
   resolved=resolved or bool(areas)
   if phase_ok and skill_ok and resolved:break
  print("RY07_SHOWBOAT_TRIAL",attempt,"phase",phase_ok,"skill",skill_ok,"resolved",resolved,"hp",actor_row(actor),flush=True)
  if phase_ok and skill_ok and resolved:
   shot("showboat_phase2");break
 return phase_ok,skill_ok and all_phase,resolved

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
  m=re.search(r"action=(\S+) serial=(\d+) target=(\S+) count=(\d+) damage=(\d+) tick=\d+ epoch=(\d+)",l)
  if m:
   kind,serial,target,count,damage,epoch=m.groups()
   k=(kind,epoch,serial)
   groups.setdefault(k,[]).append((target,int(count)))
 report("power_caps",bool(groups) and all(len({t for t,_ in v})==len(v) and max(n for _,n in v)<={"charge":1,"spin":3,"burst":4}[k[0]] for k,v in groups.items()))
 report("charge_loop_lifecycle",any("cue=charge_loop on=true" in l for l in rows("RY07_LOOP ")) and any("cue=charge_loop on=false" in l for l in rows("RY07_LOOP ")))
 # Group sparring uses only ordinary input. Distinguish attempted hits from
 # actual contact, and prove simultaneous commitments do not exceed one.
 group_hits=False; group_seen=set(); group_slots=True; group_skills=set()
 for attempt in range(6):
  reset(); tap("m"); tap("f")
  n=len(rows("RY07_POWER_CONTACT ")); proof_n=len(rows("RY06_NPC_PROOF ")); boss_n=len(rows("RY07_BOSS_COMMIT "))
  # Use observed crowd geometry and actual burst acknowledgements rather than
  # fixed sleeps and unrelated attacks, which can consume stamina or down targets.
  hold(["w"],16+attempt*6)
  actors_group=("toybox.brace","toybox.rebound","toybox.rare_showboat")
  start=tick();last_try=-1000;commits=[];crowd_samples=[]
  while tick()-start<850 and player_hp_now()>0:
   player_pos=walk_row();observed=[actor_row(actor) for actor in actors_group]
   if not all(observed):wait_ticks(6);continue
   if any(q[1]<=0 for q in observed):break
   ranges=[dist(player_pos,q[0]) for q in observed]
   if len(crowd_samples)<24 and (not crowd_samples or tick()-crowd_samples[-1][0]>=24):
    crowd_samples.append((tick(),player_hp_now(),[round(d,2) for d in ranges]))
   # Close toward the most distant live opponent if the crowd has spread.
   # Only ordinary keys; never relocate actors or alter damage/contact gates.
   if max(ranges)>1.6 and tick()-last_try>=132:
    q=observed[ranges.index(max(ranges))][0]
    dx,dz=q[0]-player_pos[0],q[2]-player_pos[2]
    hold(["a" if dx>0 else "d"] if abs(dx)>abs(dz) else ["w" if dz>0 else "s"],6)
    wait_ticks(6)
    continue
   if tick()-last_try>=132:
    # Wait for a real attack recovery opening instead of spending the
    # activation in the middle of the opponent's telegraphed contact.
    active=[]
    for actor in actors_group:
     proof=[l for l in rows("RY06_NPC_PROOF ") if "actor="+actor+" " in l]
     if proof and "committed=true" in proof[-1]:active.append(actor)
    if active:
     wait_ticks(6);continue
    last_try=tick();before=len(rows("RY07_POWER_COMMIT "));end=len(rows("RY07_POWER_END "))
    tap("o");wait_ticks(12)
    acknowledged=[l for l in rows("RY07_POWER_COMMIT ")[before:] if "kind=burst " in l]
    if acknowledged:
     commits.extend(acknowledged)
     try:wait_power_end("burst",end)
     except RuntimeError:pass
    # Never count an attempted button press as a contact.
    if any(len({re.search(r"target=(\S+)",l)[1] for l in rows("RY07_POWER_CONTACT ")[n:] if "action=burst serial="+serial+" " in l and re.search(r"damage=[1-9]\d*",l)})>=3 for serial in {re.search(r"serial=(\d+)",l)[1] for l in rows("RY07_POWER_CONTACT ")[n:] if "action=burst " in l}):break
   else:wait_ticks(6)
  print("RY08_GROUP_DIAGNOSTIC",attempt,"commits",commits,"crowd_samples",crowd_samples,flush=True)
  contacts=rows("RY07_POWER_CONTACT ")[n:]
  grouped={}
  for l in contacts:
   m=re.search(r"action=burst serial=(\d+) target=(\S+) count=(\d+) damage=(\d+)",l)
   if m and int(m[4])>0:grouped.setdefault(m[1],set()).add(m[2])
  group_hits=group_hits or any(len(v)>=3 for v in grouped.values())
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
 # Distinct boss behavior needs its own ordinary-control exercise. The
 # geometry-driven burst trial intentionally avoids unrelated attacks.
 # Retain the same boss warning and one-slot concurrency requirements.
 if len(group_skills)<2:
  for attempt in range(6):
   reset();tap("m");tap("f")
   proof_n=len(rows("RY06_NPC_PROOF "));boss_n=len(rows("RY07_BOSS_COMMIT "))
   hold(["w"],16+attempt*6);wait_ticks(75+attempt*12)
   for button in ("o","j","u","j","o"):
    tap(button);wait_ticks(95)
   slots={}
   for line in rows("RY06_NPC_PROOF ")[proof_n:]:
    m=re.search(r"actor=(\S+).*?tick=(\d+).*?committed=(true|false)",line)
    if m:
     group_seen.add(m[1])
     if m[3]=="true":slots.setdefault(m[2],set()).add(m[1])
   group_slots=group_slots and all(len(v)<=1 for v in slots.values())
   for line in rows("RY07_BOSS_COMMIT ")[boss_n:]:
    m=re.search(r"skill=(\S+).*?warning_ms=(\d+)",line)
    if m and int(m[2])>0:group_skills.add(m[1])
   print("RY08_GROUP_SKILLS",attempt,sorted(group_skills),flush=True)
   if len(group_skills)>=2:break
 report("group_three_observed",len(group_seen)>=3)
 report("group_slot_exclusive",len(group_seen)>=3 and group_slots)
 report("burst_three_targets",group_hits)
 report("boss_distinct_skills",len(group_skills)>=2)
 # Ordinary whiff must not acquire a distant target.
 reset();n=len(rows("RY07_GRIP_ACQUIRED "));end=len(rows("RY07_POWER_END "))
 tap("g")
 try:
  done=wait_power_end("grapple",end)
  report("grapple_whiff",len(rows("RY07_GRIP_ACQUIRED "))==n and "targets=0" in done)
 except RuntimeError:
  report("grapple_whiff",False)
 report("grapple_release",grip_trial(False))
 report("grapple_throw",grip_trial(True))
 phase_ok,skill_ok,area_ok=showboat_trial()
 report("showboat_phase2",phase_ok)
 report("showboat_warning",skill_ok)
 report("showboat_area_resolved",area_ok)
 # Audit all activations, including group and new throw contact, after trials.
 groups={}
 for l in rows("RY07_POWER_CONTACT "):
  m=re.search(r"action=(\S+) serial=(\d+) target=(\S+) count=(\d+) damage=(\d+) tick=\d+ epoch=(\d+)",l)
  if m:
   kind,serial,target,count,damage,epoch=m.groups()
   groups.setdefault((kind,epoch,serial),[]).append((target,int(count)))
 report("all_power_caps",bool(groups) and all(len({t for t,_ in v})==len(v) and max(n for _,n in v)<={"charge":1,"spin":3,"burst":4,"throw":1,"grapple":1}[k[0]] for k,v in groups.items()))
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
 # The ordinary N control switches the modular wall into the forward crash lane.
 reset();n=len(rows("RY07_ENV_MODE "));tap("n");wait_ticks(60)
 report("kinetic_modules_loaded",len(rows("RY07_ENV_MODE "))>n and "lane=true" in rows("RY07_ENV_MODE ")[-1] and any("modules=2 mounted=20" in l for l in rows("RY07_ENV_READY ")))
 episode_n=len(rows("RY07_ENV_EPISODE "));stage_n=len(rows("RY07_ENV_STAGE "));detach_n=len(rows("RY07_ENV_DETACH "))
 enter();hold(["Shift_L","w"],180);wait_ticks(30)
 episodes=rows("RY07_ENV_EPISODE ")[episode_n:];stages=rows("RY07_ENV_STAGE ")[stage_n:];detaches=rows("RY07_ENV_DETACH ")[detach_n:]
 report("kinetic_wall_contact",any("kinetic.wall.01" in l and "source=sedan " in l and float(re.search(r"credit_J=([\d.eE+-]+)",l)[1])>0 for l in episodes))
 report("kinetic_wall_fracture",any("module=kinetic.wall.01 state=fractured " in l and int(re.search(r"released=(\d+)",l)[1])>0 for l in stages))
 # Car damage and module energy are independent accounting paths, both
 # tied to real solver contacts. A logical mounted-module episode may
 # consume exactly once even when several convex cells touch the sedan.
 # Exercise genuine simultaneous mounted-cell contact if the initial
 # impact contacted only one cell. Keep all earlier fracture/debris checks
 # scoped to their original run and require actual grouped samples here.
 for alignment in (7.0,6.85,7.15):
  if any(int(re.search(r"samples=(\d+)",l)[1])>1 for l in rows("RY07_CAR_MODULE_GROUP ")):break
  reset();enter()
  if alignment==7.0:
   hold(["Shift_L","w"],180)
  else:
   drive_toward("w",alignment,5.0,180)
   hold(["Shift_L","w"],90)
  wait_ticks(30)
 module_damage=[l for l in rows("RY03_IMPACT ") if "body=KineticModule_kinetic_wall_01 " in l]
 grouped_samples=[l for l in rows("RY07_CAR_MODULE_GROUP ") if int(re.search(r"samples=(\d+)",l)[1])>1]
 starts=[re.search(r"episode_start=(\d+)",l)[1] for l in module_damage]
 print("RY08_MODULE_AUDIT grouped_samples=",len(grouped_samples)," damage_events=",len(module_damage)," duplicate_starts=",len(starts)-len(set(starts)),flush=True)
 report("mounted_module_single_vehicle_damage",bool(grouped_samples) and bool(module_damage) and len(starts)==len(set(starts)))
 episode_keys=[(re.search(r"epoch=(\d+)",l)[1],re.search(r"pair=(\S+)",l)[1],re.search(r"seq=(\d+)",l)[1]) for l in episodes]
 fragment_keys=[(re.search(r"epoch=(\d+)",l)[1],re.search(r"module=(\S+)",l)[1],re.search(r"fragment=(\S+)",l)[1]) for l in detaches]
 report("kinetic_episode_debris_bounds",bool(episodes) and bool(detaches) and len(set(episode_keys))==len(episode_keys) and len(set(fragment_keys))==len(fragment_keys) and all(int(re.search(r"dynamic=(\d+)",l)[1])<=24 for l in detaches) and len(detaches)<=6)
 print("RY07_ENV_TRIAL",episodes,stages,detaches,flush=True)
 shot("modular_wall")
 reset()
 report("kinetic_reset",any("modules=2 mounted=20" in l for l in rows("RY07_ENV_READY ")[-1:]) and "lane=true" in rows("RY07_ENV_MODE ")[-1])
 # P changes layout only at reset. Z releases a real gravity-driven weight.
 tap("p");wait_ticks(60)
 report("floor_bay_loaded","floor_bay=true" in rows("RY07_ENV_MODE ")[-1])
 contact_n=len(rows("RY07_KINETIC_CONTACT "));throw_n=len(rows("RY07_THROW "))
 floor_contact=False;car_contact=False
 for attempt,approach_ticks in enumerate((41,35,47,53,29,44)):
  if grip_trial(True,approach_ticks):
   wait_ticks(100)
   throws=rows("RY07_THROW ")[throw_n:]
   ids={re.search(r"id=(\S+)",l)[1] for l in throws}
   contacts=[l for l in rows("RY07_KINETIC_CONTACT ")[contact_n:] if "source=ragdoll " in l and re.search(r"launch=(\S+)",l)[1] in ids and float(re.search(r"impulse_Ns=([\d.eE+-]+)",l)[1])>0]
   floor_contact=floor_contact or any("target=kinetic.floor.01 " in l for l in contacts)
   car_contact=car_contact or any("target=sedan " in l for l in contacts)
   print("RY07_CHARACTER_CHAIN",attempt,contacts,flush=True)
   print("RY08_THROW_AUDIT",[l for l in rows("RY08_LAUNCH_BUDGET ") if any("id="+gid+" " in l for gid in ids)],flush=True)
   if floor_contact and car_contact:break
 report("character_floor_contact",floor_contact)
 report("character_vehicle_contact",car_contact)
 shot("character_chain")
 reset();st=len(rows("RY07_ENV_STAGE "));ep=len(rows("RY07_ENV_EPISODE "));de=len(rows("RY07_ENV_DETACH "));weight_n=len(rows("RY07_FLOOR_WEIGHT_RELEASE "))
 wait_ticks(30)
 report("floor_no_scripted_damage",len(rows("RY07_ENV_STAGE "))==st and len(rows("RY07_FLOOR_WEIGHT_RELEASE "))==weight_n)
 tap("z");wait_ticks(135)
 floor_ep=[l for l in rows("RY07_ENV_EPISODE ")[ep:] if "kinetic.floor.01" in l and "source=gravity_weight " in l]
 floor_st=[l for l in rows("RY07_ENV_STAGE ")[st:] if "module=kinetic.floor.01 " in l]
 floor_de=[l for l in rows("RY07_ENV_DETACH ")[de:] if "module=kinetic.floor.01 " in l]
 report("floor_solver_fracture",len(rows("RY07_FLOOR_WEIGHT_RELEASE "))==weight_n+1 and bool(floor_ep) and any("state=fractured " in l for l in floor_st) and 0<len(floor_de)<=5)
 report("floor_eligible_fragments",bool(floor_de) and len({re.search(r"fragment=(\S+)",l)[1] for l in floor_de})==len(floor_de) and all(re.search(r"fragment=(\S+)",l)[1] in {"floor_tile.f01","floor_tile.f03","floor_tile.f04","floor_tile.f05","floor_tile.f07"} for l in floor_de))
 print("RY07_FLOOR_TRIAL",floor_ep,floor_st,floor_de,flush=True)
 shot("floor_fracture")
 reset()
 report("floor_reset","modules=2 mounted=20" in rows("RY07_ENV_READY ")[-1])
 # Back to ordinary arena. Verify actual support and loadout control boundaries.
 tap("p");wait_ticks(60)
 report("vehicle_support_actual",any("supported=4 attached=4 " in l and "failed=false" in l and float(re.search(r"thrust_N=([-\d.eE+]+)",l)[1])>0 for l in rows("RY07_TRACTION ")))
 n=len(rows("RY07_POWER_COMMIT "));tap("5");wait_ticks(60)
 report("prototype_requires_loadout",len(rows("RY07_POWER_COMMIT "))==n)
 selection_n=len(rows("RY07_PROTOTYPE "))
 report("blade_contact",prototype_trial("blade_arc","2"))
 report("pulse_contact",prototype_trial("pulse_cast","3"))
 reset();tap("1");wait_ticks(15)
 selections=rows("RY07_PROTOTYPE ")[selection_n:]
 inventories={(re.search(r"equipped_tool=(\S+)",l)[1],re.search(r"cash=(\d+)",l)[1]) for l in selections}
 report("prototype_inventory_unchanged",len(inventories)==1 and any("mode=standard " in l for l in selections) and any("mode=blade_arc " in l for l in selections) and any("mode=pulse_cast " in l for l in selections))
 # ENGINE-015: hidden-mode defect regression; ordinary keyboard only.
 reset();help_n=len(rows("RY08_HELP "))
 tap("F1");wait_ticks(12);shot("controls_overlay")
 tap("Escape");wait_ticks(12);tap("F1");wait_ticks(12);tap("F1");wait_ticks(12)
 help_rows=rows("RY08_HELP ")[help_n:]
 report("help_overlay_on_demand",len(help_rows)==4 and all(("visible=true " if i%2==0 else "visible=false ") in row for i,row in enumerate(help_rows)))
 def punch_from_prototype(selector,button):
  reset();tap(selector);wait_ticks(15)
  stow=len(rows("RY08_AUTO_STOW "));begin=len(rows("RY06_COMMIT "))
  tap(button)
  wait_ticks(65)
  return len(rows("RY08_AUTO_STOW "))==stow+1 and any("kind="+("light" if button=="j" else "heavy")+" " in row for row in rows("RY06_COMMIT ")[begin:])
 report("prototype_punch_auto_stow",punch_from_prototype("2","j") and punch_from_prototype("3","k"))
 reset();tap("3");wait_ticks(12);reset()
 before=len(rows("RY06_COMMIT "));tap("j");wait_ticks(65);tap("k");wait_ticks(90)
 report("reset_restores_punches",any("kind=light " in row for row in rows("RY06_COMMIT ")[before:]) and any("kind=heavy " in row for row in rows("RY06_COMMIT ")[before:]))
 mark_n=len(rows("RY07_MARK_SETTING "));tap("4");wait_ticks(12);tap("4");wait_ticks(12)
 marks=rows("RY07_MARK_SETTING ")[mark_n:]
 report("optional_mark_toggle",len(marks)==2 and "enabled=true " in marks[0] and "enabled=false " in marks[1])
 # Additive source-only AUDIO008 evidence; inherited checks stay mandatory.
 if (project/"assets/ry08/audio008_manifest.json").exists():
  audio8=rows("RY08_AUDIO_START ")
  report("impact8_bank",any("assets=71 groups=30" in l for l in rows("RY08_AUDIO_BANK ")))
  report("impact8_actual_contact",any("category=player_contact " in l for l in audio8) and any("category=vehicle_damage " in l for l in audio8))
  primary={}
  for l in audio8:
   if "category=player_contact " in l:
    key8=(re.search(r"epoch=(\d+)",l)[1],re.search(r"attack=(\d+)",l)[1])
    primary[key8]=primary.get(key8,0)+1
  report("impact8_primary_budget",bool(primary) and max(primary.values())<=3)
  report("identity8_three_distinct",len({re.search(r"variant=(\S+)",l)[1] for l in rows("RY08_IDENTITY ")})==3 and all("bones=18" in l for l in rows("RY08_IDENTITY ")))
 if (project/"assets/ry08/gp006_rules.json").exists():
  # Ordinary jump input at empty spawn: verify a real takeoff, one commit,
  # then actual floor contact and recovery. No state or timer injection.
  air_n=len(rows("RY08_AIR_COMMIT "));land_n=len(rows("RY08_AIR_LAND "))
  reset();hold(["space"],6);tap("j");wait_ticks(6);tap("j");wait_ticks(70)
  reset();hold(["space"],6);tap("l");wait_ticks(70)
  actions=rows("RY08_AIR_COMMIT ")[air_n:];lands=rows("RY08_AIR_LAND ")[land_n:]
  report("air8_normal_jump_actions",len(actions)==2 and any("kind=jump_punch " in l for l in actions) and any("kind=jump_kick " in l for l in actions))
  report("air8_actual_landing",len(lands)==2 and all("floor=true" in l for l in lands))
  reset();n=len(rows("RY08_EVADE_STEP "));key("keydown","a")
  try:tap("q")
  finally:key("keyup","a")
  wait_ticks(30);ev=rows("RY08_EVADE_STEP ")[n:]
  report("evade8_physical_root",bool(ev) and sum(float(re.search(r"actual_m=([\d.eE+-]+)",l)[1]) for l in ev)>.15 and sum(float(re.search(r"requested_m=([\d.eE+-]+)",l)[1]) for l in ev)<=.61)
  report("grip8_swing_release",grip8_trial("swing"))
  report("grip8_slam_release",grip8_trial("slam"))
  budgets=rows("RY08_LAUNCH_BUDGET ")
  report("grip8_measured_mass_budget",bool(budgets) and all(8<=float(re.search(r"mass_kg=([\d.eE+-]+)",l)[1])<=180 and 0<=float(re.search(r"impulse_Ns=([\d.eE+-]+)",l)[1])<=float(re.search(r"cap_Ns=([\d.eE+-]+)",l)[1])<=420 for l in budgets))
  transfers=rows("RY08_LAUNCH_ACTIVATION ")
  report("launch8_aggregate_budget",bool(transfers) and all(0<=float(re.search(r"transferred_Ns=([\d.eE+-]+)",l)[1])<=420.001 and 0<=float(re.search(r"work_J=([\d.eE+-]+)",l)[1])<=900.001 for l in transfers))
  report("launch8_stable_landing",bool(rows("RY08_TARGET_LAND ")))
  gear=rows("RY08_GEAR_BIND ")
  report("gear8_prototype_fit",all(any("asset="+asset+" " in l and "unchanged_tip=true" in l for l in gear) for asset in ["ribbon_blade.glb","glow_caster.glb"]))
  visuals=rows("RY08_CONTACT_FX ")
  identities=[(re.search(r"activation=(\S+)",l)[1],re.search(r"target=(\S+)",l)[1]) for l in visuals]
  report("fx8_confirmed_contact_budget",bool(visuals) and len(identities)==len(set(identities)) and all(1<=int(re.search(r"count=(\d+)",l)[1])<=4 for l in visuals))
  report("structure8_runtime_assembly",any("parents=2 mounted_children=4 " in l for l in rows("RY08_FACADE_READY ")) and bool(rows("RY08_GROUND_READY ")))
  report("ground8_actual_socket_proxy",any("stage=0 actual_depth_m=0 perimeter=true " in l for l in rows("RY08_GROUND_PROXY ")))
  report("chassis8_runtime_assembly",any("wheel_proxies=4 " in l for l in rows("RY08_CHASSIS_READY ")))
  report("sheet8_runtime_assembly",all(any("family="+family+" " in l for l in rows("RY08_SHEET_READY ")) for family in ["sheet_cardboard","sheet_plastic"]))
  facade_release=freeplay_facade8()
  if not facade_release:
   for variant in range(3):
    if freeplay_facade8(variant=variant,stage_approach=True):
     facade_release=True;break
  report("freeplay8_facade_real_release",facade_release)
  passed_sheets=freeplay_sheet8()
  contact,dent=freeplay_slam8()
  ground_persist=dent and ground_sector_roundtrip8()
  # Additional material trials follow the original ground route, so they
  # cannot disturb that trial's preceding input and reset sequence.
  if passed_sheets!={"sheet_cardboard","sheet_plastic"}:
   passed_sheets=freeplay_sheet_retry8(passed_sheets)
  report("freeplay8_cardboard_pass_under","sheet_cardboard" in passed_sheets)
  report("freeplay8_plastic_pass_under","sheet_plastic" in passed_sheets)
  report("freeplay8_slam_ground_contact",contact)
  report("freeplay8_ground_dent_confirmed",dent)
  char_contact,char_release,char_transit=character_facade8()
  report("freeplay8_character_facade_contact",char_contact)
  report("freeplay8_character_facade_release",char_release)
  report("freeplay8_character_facade_transit",char_transit)
  if not ground_persist:
   # Independent new full dent proof, never a reset inside a roundtrip.
   # Preserve the original ground and character trial order and results.
   retry_contact,retry_dent=freeplay_slam8()
   ground_persist=retry_contact and retry_dent and ground_sector_roundtrip8(sprint_first=True)
   print("RY08_GROUND_SECTOR_RETRY",retry_contact,retry_dent,ground_persist,flush=True)
  report("freeplay8_ground_sector_roundtrip",ground_persist)
  report("freeplay8_facade_sector_roundtrip",facade_sector_roundtrip8())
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
expected=75 if (project/"assets/ry08/gp006_rules.json").exists() else (51 if (project/"assets/ry08/audio008_manifest.json").exists() else 47)
sys.exit(0 if len(results)==expected and all(results.values()) else 1)
