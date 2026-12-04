#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    art=Path(tmp)/'art_data.js'
    subprocess.run([sys.executable,str(root/'tools/pack_art_04.py'),str(root/'assets/art'),str(art)],check=True)
    base=(root/'builds/stickman_sandbox_03.html').read_text()
    engine=(root/'engine/waterfront04.js').read_text()
    first='// Timing, stamina, jump, guard and passive ragdoll response. Existing witness logic retained.'
    end="addEventListener('keydown',e=>{if(e.key.toLowerCase()==='n'"
    assert engine.count(first)==engine.count(end)==1
    i,j=engine.index(first),engine.index(end)
    engine=engine[:i]+(root/'engine/combat05_runtime.js').read_text()+'\n'+engine[j:]
    engine=engine.replace('baseLoad();dolls.clear();windup=null;', 'baseLoad();dolls.clear();window.engine05.reset();windup=null;')
    engine=engine.replace("+'%';};", "+'%  ·  '+window.engine05.phase().toUpperCase();};")
    engine=engine.replace('drawMap();drawHUD()};', "if(window.engine05.flash()){ctx.fillStyle='rgba(220,65,50,.10)';ctx.fillRect(0,0,W,H)}drawMap();drawHUD()};")
    assert base.count('function loop(t)')==1
    s=base.replace('function loop(t)',art.read_text()+(root/'engine/combat05.js').read_text()+engine+'\nfunction loop(t)')
    s=s.replace('BUILD 0.2','BUILD 0.5A DEV').replace('Sandbox Lab 0.3','Waterfront 0.5A — Combat preview').replace('SANDBOX LAB 0.3','WATERFRONT 0.5A DEV').replace('brake &nbsp;','jump / brake &nbsp; <kbd>B</kbd> guard &nbsp; <kbd>N</kbd> time &nbsp;')
    out=root/'builds/stickman_waterfront_05a.html';out.write_text(s);print(out)
