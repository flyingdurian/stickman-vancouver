"""Launch CI-exported Web probe locally, using actual keyboard input. No public hosting."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import shutil
root=Path("builds/engine006-probe/Web").resolve()
assert (root/"index.wasm").is_file()
handler=partial(SimpleHTTPRequestHandler,directory=str(root))
server=ThreadingHTTPServer(("127.0.0.1",0),handler)
Thread(target=server.serve_forever,daemon=True).start()
messages=[];errors=[]
try:
 with sync_playwright() as p:
  exe=shutil.which("google-chrome") or shutil.which("chromium")
  browser=p.chromium.launch(executable_path=exe,args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
  page=browser.new_page(viewport={"width":1000,"height":650})
  page.on("console",lambda m:(messages.append(m.text),print("browser:",m.type,m.text,flush=True)))
  page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(f"http://127.0.0.1:{server.server_port}/index.html",timeout=60000)
  for i in range(120):
   if any("PROBE version=" in m for m in messages):break
   page.wait_for_timeout(500)
  assert any("PROBE version=" in m and "imported_rig=true" in m and "web=true" in m for m in messages),messages[-20:]
  page.locator("canvas").click()
  page.keyboard.press("Space")
  for i in range(100):
   if any("PROBE_MANUAL_RESULT" in m for m in messages):break
   page.wait_for_timeout(250)
  result=[m for m in messages if "PROBE_MANUAL_RESULT" in m]
  assert result and "pass=true" in result[-1] and "web=true" in result[-1],result or messages[-20:]
  assert not errors,errors
  print("WEB_SMOKE_RESULT keyboard_contact=true imported_rig=true errors=0 renderer=software_WebGL_test")
  browser.close()
finally:
 server.shutdown()
