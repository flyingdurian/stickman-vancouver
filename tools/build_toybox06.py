#!/usr/bin/env python3
"""Build exact fallback from checksum-pinned 0.5B artifact and AUDIO-003 archive."""
import argparse,base64,hashlib,json,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--audio',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();r=Path(__file__).resolve().parents[1]
def check(path,expected):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,f'Checksum mismatch {path}'
check(a.base,'4dc086d6edf06e251d2f7433735a54fbd9f44d46f92fe1d3202df85fb0b7a31a');check(a.audio,'990e2f3d46004dbee18b5d13c9aaa114ad14fb875ea1a276b03fb117946784a0')
with zipfile.ZipFile(a.audio) as z:
 assert z.testzip() is None
 m=json.loads(z.read('assets/audio/runtime/v0.3/audio003/manifest.json')); bank={}
 for v in m['assets']:
  raw=z.read(v['runtime_path']);assert hashlib.sha256(raw).hexdigest()==v['runtime_sha256'];assert hashlib.sha256(z.read(v['source_path'])).hexdigest()==v['source_sha256']
  key=v['runtime_path'].split('v0.3/')[1];bank[key]={'data':base64.b64encode(raw).decode(),'loop':v['loop'],'start':v['loop_start_sample'],'end':v['loop_end_sample_exclusive'],'gain':v['gain_db'],'max':v['max_distance_m'],'channels':v['channels']}
s=a.base.read_text(); marker='\nwindow.engine04={';assert s.count(marker)==1
# engine05b has already initialized at insertion; actual renderer and physics stay intact.
s=s.replace(marker,'\nObject.assign(AUDIO05B,'+json.dumps(bank,separators=(',',':'))+');\n'+(r/'engine/toybox06_core.js').read_text()+'\n'+(r/'engine/toybox06.js').read_text()+marker)
s=s.replace('radius:.115','radius:.17').replace('radius:.14})','radius:.19})');s=s.replace('Waterfront 0.5B — Physics Playground','0.6A — Physics Toybox (browser fallback)').replace('WATERFRONT 0.5B DEV / SINGLE PLAYER / OFFLINE','GENERATION II · 0.6A FALLBACK · OFFLINE').replace('A rainy, fictionalized Vancouver district. Walk the streets, talk to pedestrians, drive vehicles, experiment with street interactions, combat and a reactive city. No missions.','Physics Toybox: two fictional sparring opponents, breakable practice wall, driving, loot and gear. This is a browser experiment, not Godot or Jolt.').replace('Enter the city','Enter the toybox').replace('Physics playground: expressive ragdolls, fleet collisions, crowd festival and real audio assets. Development checkpoint; not a release.','WASD move · J punch · K kick · B guard · L dodge · E drive · I equipment · T reset · V impact preview. No editor needed.').replace('<kbd>G</kbd> festival','<kbd>I</kbd> gear &nbsp; <kbd>T</kbd> reset &nbsp; <kbd>V</kbd> audio test').replace('<kbd>F</kbd> talk','').replace('OPEN WORLD LAB / BUILD 0.5B','GENERATION II / 0.6A FALLBACK')
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(s);print('Built',a.out,a.out.stat().st_size,'bytes; AUDIO-003',len(bank),'verified derivatives',hashlib.sha256(a.out.read_bytes()).hexdigest())
