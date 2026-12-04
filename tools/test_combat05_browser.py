"""Lead-owned deterministic runtime checks; not independent QA or GPU benchmark."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'builds/stickman_waterfront_05a.html').read_text()
# Disable RAF for deterministic stepping; no real-time performance claim.
html=html.replace('<head>','<head><script>window.requestAnimationFrame=()=>0;</script>',1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':1280,'height':800}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html,timeout=20000)
    assert page.evaluate('typeof engine05')=='object', errors
    page.evaluate('''()=>{started=true;paused=false;document.getElementById('cover').classList.add('hidden');window.prepare05=(distance=.60)=>{engine05.reset();wanted=0;police.length=0;player.x=0;player.z=0;player.heading=0;player.hp=100;player.car=null;player.moving=0;for(let k in keys)keys[k]=false;for(const q of npcs){q.x=60;q.z=60;q.target={x:60,z:60};q.timer=100;q.angry=false;q.fear=0;q.hp=100;q.reaction=0;q.bravery=.2;q.aggression=.2;q.moving=0}const n=npcs[0];n.x=0;n.z=distance;n.heading=Math.PI;return n};window.step05=(frames=80)=>{for(let i=0;i<frames;i++)update(1/120)}}''')
    tests={
      'actual rig contact once': '''()=>{let n=prepare05(.60);strike(false);step05();return n.hp===81&&engine05.events().filter(e=>e.kind==='hit').length===1}''',
      'out of reach': '''()=>{let n=prepare05(2);strike(false);step05();return n.hp===100&&engine05.events().some(e=>e.kind==='miss')}''',
      'behind solid': '''()=>{let n=prepare05(.60);buildings.push({x:0,z:.30,w:.2,d:.10,h:2});try{strike(false);step05();return n.hp===100}finally{buildings.pop()}}''',
      'front guard before damage': '''()=>{let n=prepare05(.60),s=engine05.state(n);n.guardUntil=sim+2;s.guard=true;strike(false);step05(40);return n.hp===97&&engine05.events().some(e=>e.kind==='guard')}''',
      'NPC uses same contact resolver': '''()=>{let n=prepare05(.55);engine05.begin(n,'punch');step05(40);return player.hp===81&&engine05.events().some(e=>e.kind==='hit'&&e.target==='player')}''',
      'player guard vs NPC': '''()=>{let n=prepare05(.55);keys.b=true;engine05.begin(n,'punch');step05(40);keys.b=false;return player.hp===97&&engine05.events().some(e=>e.kind==='guard'&&e.target==='player')}''',
      'physical knockdown and recovery': '''()=>{let n=prepare05(.6);n.hp=10;strike(false);step05(40);let down=n.downUntil>sim&&engine04.state().ragdolls===1;step05(480);return down&&n.downUntil===0&&n.hp>=55&&!blocked(n.x,n.z,.3)}''',
      'jump and walk remain operational': '''()=>{prepare05(2);let z=player.z;keys.w=true;step05(30);keys.w=false;let moved=player.z!==z;keys[' ']=true;step05(12);keys[' ']=false;return moved&&engine04.state().jumpY>0}''',
    }
    for name,expr in tests.items():
        result=page.evaluate(expr);print(('PASS' if result else 'FAIL'),name,flush=True)
        if not result: print(page.evaluate('({events:engine05.events(),hp:player.hp,npc:npcs[0].hp,state:engine04.state()})'),flush=True)
        assert result,name
    page.evaluate('()=>{prepare05(.60);strike(false);step05(30);render()}')
    assert not errors,errors
    print('PASS render; no observed page errors; renderer:',page.evaluate('engine04.state().renderer'))
    b.close()
