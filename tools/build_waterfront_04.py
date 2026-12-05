#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    art=Path(tmp)/'art_data.js'
    subprocess.run([sys.executable,str(root/'tools/pack_art_04.py'),str(root/'assets/art'),str(art)],check=True)
    base=(root/'builds/stickman_sandbox_03.html').read_text()
    assert base.count('function loop(t)')==1, 'unexpected Lab 0.3 base'
    s=base.replace('function loop(t)',art.read_text()+(root/'engine/waterfront04.js').read_text()+'\nfunction loop(t)')
    s=s.replace('BUILD 0.2','BUILD 0.4').replace('Sandbox Lab 0.3','Waterfront 0.4').replace('SANDBOX LAB 0.3','WATERFRONT 0.4').replace('brake &nbsp;','jump / brake &nbsp; <kbd>B</kbd> guard &nbsp; <kbd>N</kbd> time &nbsp;').replace('This is a small 3D simulation test, not a completed game.','Waterfront district with original ART-001 geometry, articulated characters and experimental physics. WebGL 2 or software depth-buffer rendering. Not a completed game.')
    out=root/'builds/stickman_waterfront_04.html';out.write_text(s)
    print('Built',out)
