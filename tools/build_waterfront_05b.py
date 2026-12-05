#!/usr/bin/env python3
"""Build offline HTML; requires verified AUDIO-002 archive (or --silent for developer-only fixture)."""
from pathlib import Path
import argparse,subprocess,sys,tempfile,json,zipfile,base64,hashlib
root=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--audio-zip',type=Path);ap.add_argument('--silent',action='store_true');a=ap.parse_args()
if not a.audio_zip and not a.silent:ap.error('--audio-zip required (or explicit --silent)')
if a.audio_zip:
 assert hashlib.sha256(a.audio_zip.read_bytes()).hexdigest()=='1ffea647690855dcddb29a60b676d495774185ce566f087aa12fae19004b3ad1','Wrong AUDIO-002 archive'
 with zipfile.ZipFile(a.audio_zip) as z:
  m=json.loads(z.read('assets/audio/runtime/v0.3/manifest.json'));audio={}
  for v in m['assets']:
   path=v['runtime_path'];raw=z.read(path);assert hashlib.sha256(raw).hexdigest()==v['runtime_sha256'],path
   key=path.split('v0.3/')[1];audio[key]={'data':base64.b64encode(raw).decode(),'loop':v['loop'],'start':v['loop_start_sample'],'end':v['loop_end_sample'],'gain':v['gain_suggestion_db'],'channels':v['channels'],'max':v['max_distance_m']}
else:audio={}
p=json.loads((root/'data/simulation/personality_profiles.json').read_text())['profiles'];q=json.loads((root/'data/simulation/sim002_profiles.v0.1.0.json').read_text())['profiles'];weights={v['profile_id']:v['weights'] for v in q};profiles=[{'id':v['id'],'personality':v['personality'],'traits':v['traits'],'delay':v['reaction_delay_ms'],'weights':weights[v['id']]} for v in p]
with tempfile.TemporaryDirectory() as tmp:
 art=Path(tmp)/'art.js';subprocess.run([sys.executable,str(root/'tools/pack_art_05b.py'),str(root/'assets/art'),str(art)],check=True)
 base=(root/'builds/stickman_sandbox_03.html').read_text();engine=(root/'engine/waterfront04.js').read_text();runtime=(root/'engine/combat05_runtime.js').read_text();core=(root/'engine/combat05.js').read_text()
 # Legacy car/AI integration is replaced, not double-stepped. The player on-foot path and NPC routine remain.
 start=base.index('if(player.car){let c=player.car;c.speed=');end=base.index('else{let dx=Math.sin(angle)*u',start)
 base=base[:start]+"if(player.car){player.x=player.car.x;player.z=player.car.z;player.heading=player.car.heading;}"+base[end:]
 start=base.index('for(const c of cars)if(c.ai){let advance=');end=base.index('\nfor(const n of npcs)',start);base=base[:start]+base[end:]
 # Simplify movement restrictions, remove old car-ped hit path (new contact solver handles all moving cars).
 runtime=runtime.replace('const locked=!!ps.action||ps.guard||player.downUntil>sim||ps.stunUntil>sim','const locked=player.downUntil>sim||ps.stunUntil>sim')
 start=runtime.index(' if(player.car&&Math.abs(player.car.speed)>4)');end=runtime.index('\n for(const n of [player,...npcs])',start);runtime=runtime[:start]+runtime[end:]
 runtime=runtime.replace('if(n.fear>0)', 'if(n.fear>0)')
 # Shorter startup and less stamina burden; preserve original damage, contact and guard checks.
 core=core.replace('wind:.16,active:.12,recover:.28,cost:12','wind:.09,active:.15,recover:.18,cost:6').replace('wind:.26,active:.14,recover:.42,cost:23','wind:.16,active:.17,recover:.28,cost:12')
 first='// Timing, stamina, jump, guard and passive ragdoll response. Existing witness logic retained.';end="addEventListener('keydown',e=>{if(e.key.toLowerCase()==='n'";i,j=engine.index(first),engine.index(end);engine=engine[:i]+runtime+'\n'+(root/'engine/playground05b.js').read_text()+'\n'+engine[j:]
 engine=engine.replace('baseLoad();dolls.clear();windup=null;', 'baseLoad();dolls.clear();window.engine05.reset();window.engine05b.resetPhysics();windup=null;')
 engine=engine.replace('draw(city);for(const p of placement)', 'draw(city);drawArt05();for(const p of placement)')
 engine=engine.replace('verts=[];for(const v of cars)carModel(v);','verts=[];drawProps05();for(const v of cars)if(!models[v.model05]||!drawVehicle05(v))carModel(v);')
 engine=engine.replace('for(const n of npcs)actor(n);','for(const n of npcs)actor05(n);')
 engine=engine.replace('Math.min(760,Math.round(W))','Math.min(540,Math.round(W))')
 engine=engine.replace('drawMap();drawHUD()};','drawMap();drawHUD();hud05()};')
 # Model name and audio bank are baked in; no external resources/network required.
 data='const AUDIO05B='+json.dumps(audio,separators=(',',':'))+';\nconst SIM05B='+json.dumps(profiles,separators=(',',':'))+';\n'
 s=base.replace('function loop(t)',art.read_text()+data+core+'\n'+(root/'engine/physics05b.js').read_text()+'\n'+engine+'\nfunction loop(t)')
 s=s.replace('function loop(t){let dt=Math.min((t-last)/1000,.05);last=t;update(dt);render();requestAnimationFrame(loop)}requestAnimationFrame(loop);','let accum05B=0;function loop(t){let dt=Math.min((t-last)/1000,.15);last=t;if(!paused){accum05B=Math.min(.15,accum05B+dt);while(accum05B>=1/60){update(1/60);accum05B-=1/60}}else{accum05B=0;update(0)}render();requestAnimationFrame(loop)}requestAnimationFrame(loop);')
 s=s.replace('BUILD 0.2','BUILD 0.5B DEV').replace('Sandbox Lab 0.3','Waterfront 0.5B — Physics Playground').replace('SANDBOX LAB 0.3','WATERFRONT 0.5B DEV').replace('brake &nbsp;','jump / brake &nbsp; <kbd>B</kbd> guard &nbsp; <kbd>G</kbd> festival &nbsp; <kbd>N</kbd> time &nbsp;')
 s=s.replace('This is a small 3D simulation test, not a completed game.','Physics playground: expressive ragdolls, fleet collisions, crowd festival and real audio assets. Development checkpoint; not a release.')
 out=root/'builds/stickman_waterfront_05b.html';out.write_text(s);print(out,out.stat().st_size,'bytes',len(audio),'audio files',len(profiles),'profiles')
