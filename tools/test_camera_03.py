from pathlib import Path
from playwright.sync_api import sync_playwright

p = Path(__file__).resolve().parents[1] / "builds" / "stickman_sandbox_03.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width":1200,"height":750})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content(p.read_text(encoding="utf-8"))
    page.click("#start")
    out = page.evaluate("""()=>{let total=0,inside=0,near=0,los=0;for(const b of buildings){for(const side of [-1,1]){player.x=b.x+side*(b.w/2+.55);player.z=b.z; if(blocked(player.x,player.z,.4))continue;for(let i=0;i<16;i++){angle=i*Math.PI/8;setupCam();total++;if(buildings.some(o=>Math.abs(cam.x-o.x)<o.w/2&&Math.abs(cam.z-o.z)<o.d/2&&cam.y>0&&cam.y<o.h))inside++;let v=view([player.x,1.25,player.z]);if(v[2]<.25)near++;if(boomFraction([player.x,1.25,player.z],[cam.x,cam.y,cam.z])<.95)los++;}}}player.x=3;player.z=10;angle=.14;return {samples:total,inside,near,los}}""")
    page.keyboard.down("w")
    page.wait_for_timeout(350)
    page.keyboard.up("w")
    out["movement"] = page.evaluate("({x:player.x,z:player.z,phase:player.phase})")
    out["errors"] = errors
    print(out)
    assert out["samples"] > 0 and out["inside"] == out["near"] == out["los"] == 0 and not errors
    browser.close()
