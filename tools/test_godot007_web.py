from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import shutil,re
root=Path("builds/engine007/Web").resolve()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
messages=[];errors=[]
try:
 with sync_playwright() as p:
  exe=shutil.which("google-chrome") or shutil.which("chromium")
  browser=p.chromium.launch(executable_path=exe,args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
  page=browser.new_page(viewport={"width":1280,"height":760})
  page.on("console",lambda m:(messages.append(m.text),print("browser:",m.type,m.text,flush=True)))
  page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(f"http://127.0.0.1:{server.server_port}/index.html",timeout=60000)
  for i in range(150):
   if any("TOYBOX_READY" in m for m in messages):break
   page.wait_for_timeout(500)
  assert any("TOYBOX_READY" in m and "web=true" in m for m in messages),messages[-20:]
  page.locator("canvas").click()
  page.keyboard.down("w");page.wait_for_timeout(500);page.keyboard.up("w")
  for i in range(6):
   page.keyboard.press("j");page.wait_for_timeout(650)
  page.wait_for_timeout(1600)
  page.screenshot(path="builds/engine007/Web-playtest.png")
  assert any("TOYBOX_CONTACT player->" in m for m in messages),messages[-25:]
  assert any("TOYBOX_CONTACT" in m and "->player" in m for m in messages),messages[-25:]
  assert not errors,errors
  assert not any("SCRIPT ERROR" in m for m in messages),messages[-25:]
  print("WEB_TOYBOX_RESULT actual_keyboard_contact=true retaliation=true page_errors=0")
  browser.close()
finally:server.shutdown()
