from playwright.sync_api import sync_playwright
from pathlib import Path
import json
p=Path(__file__).resolve().parents[1]/'builds/stickman_waterfront_04.html'
preview=p.parent
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 pg=b.new_page(viewport={'width':1280,'height':800});errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('console',lambda x: print('console',x.type,x.text[:300]) if x.type=='error' else None)
 try:pg.set_content(p.read_text(),timeout=20000)
 except Exception as e:print('set_content',str(e)[:400]);raise
 pg.wait_for_timeout(900);print('initial',errors,pg.evaluate('typeof engine04'))
 if pg.evaluate('typeof engine04')=='undefined':raise RuntimeError(errors)
 pg.click('#start');pg.wait_for_timeout(900);print('state',pg.evaluate('engine04.state()'));pg.screenshot(path=str(preview/'waterfront_day.png'))
 print('GL error',pg.evaluate('engine04.gl?.getError()??null'))
 pg.keyboard.down('w');pg.wait_for_timeout(650);pg.keyboard.up('w');print('walk',pg.evaluate('({x:player.x,z:player.z,phase:player.phase})'))
 pg.keyboard.down(' ');pg.wait_for_timeout(150);print('jump',pg.evaluate('engine04.state().jumpY'));pg.keyboard.up(' ');pg.wait_for_timeout(1000)
 pg.evaluate('()=>{let n=npcs[0]; n.x=player.x+1;n.z=player.z+1;n.reaction=0;n.bravery=.1;n.hp=20;n.downUntil=0;player.attackUntil=0}');pg.keyboard.press('j');pg.wait_for_timeout(800);print('combat',pg.evaluate('({hp:npcs[0].hp,down:npcs[0].downUntil>sim,rag:engine04.state().ragdolls,stamina:engine04.state().stamina})'));pg.screenshot(path=str(preview/'waterfront_combat.png'))
 pg.keyboard.press('n');pg.wait_for_timeout(400);pg.screenshot(path=str(preview/'waterfront_night.png'));pg.keyboard.press('h');pg.wait_for_timeout(200);print('phone',pg.evaluate('phoneOpen'));pg.keyboard.press('h');pg.keyboard.press('p');pg.wait_for_timeout(150);print('save',pg.evaluate('(()=>{try{return !!localStorage.getItem("stickman-save-v2")}catch(e){return e.message}})()'));pg.keyboard.press('o');pg.wait_for_timeout(300);print('final errors',errors,'GL error',pg.evaluate('engine04.gl?.getError()??null'));b.close()
