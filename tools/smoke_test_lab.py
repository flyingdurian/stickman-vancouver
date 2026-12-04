from playwright.sync_api import sync_playwright
from pathlib import Path
p=Path(__file__).resolve().parents[1] / 'builds/stickman_sandbox_02.html'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1200,'height':750});errs=[];page.on('pageerror',lambda e:errs.append(str(e)));page.set_content(p.read_text().replace('<script>', '<script>Object.defineProperty(window,"localStorage",{value:(()=>{const m=new Map();return {setItem:(k,v)=>m.set(k,v),getItem:k=>m.get(k)||null}})()});'));page.click('#start');page.wait_for_timeout(500)
 results={}
 results['population']=page.evaluate('npcs.length'); results['mission_free']=page.locator('#mission').inner_text();page.evaluate('player.x=npcs[0].x-1;player.z=npcs[0].z;npcs[0].reaction=0;npcs[0].timer=5;strike(false)');results['combat_damage']=page.evaluate('npcs[0].hp');page.keyboard.press('h');results['phone']=page.locator('#phone').is_visible();page.click('#savebtn');page.evaluate('player.cash=999');page.click('#loadbtn');results['save_roundtrip']=page.evaluate('player.cash');page.click('#closebtn');page.evaluate('newsAt=sim-1');page.wait_for_timeout(100);results['news']=page.evaluate('news[0].title');results['weather_speed']=page.evaluate('cars.find(c=>c.ai).speed');page.evaluate('player.x=3;player.z=10;angle=.14');page.wait_for_timeout(250);page.screenshot(path=str(p.parent / 'preview.png'));results['errors']=errs;print(results);b.close();(p.parent.parent / 'docs/smoke-test.txt').write_text(str(results)+'\n')
