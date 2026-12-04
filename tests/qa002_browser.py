#!/usr/bin/env python3
"""QA-002 v0.1: interactive browser evidence capture. No engine changes.
Playwright + installed Chromium required. Headless runs are diagnostics, never free-play sign-off.
"""
import argparse
import functools
import hashlib
import http.server
import json
import math
import os
import platform
import socketserver
import threading
import time
from pathlib import Path

def metrics(samples):
    if not samples:
        return {"count": 0, "average_fps": None}
    ordered = sorted(samples)
    pct = lambda p: ordered[max(0, math.ceil(len(ordered)*p)-1)]
    return {"count": len(samples), "average_fps": 1000*len(samples)/sum(samples),
            "p50_ms": pct(.5), "p95_ms": pct(.95), "p99_ms": pct(.99),
            "max_ms": max(samples), "over_33_3ms": sum(x > 33.3 for x in samples)}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", nargs="?", type=Path)
    ap.add_argument("--out", type=Path, default=Path("qa002-run"))
    ap.add_argument("--seconds", type=int, default=600)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--profile", type=Path)
    ap.add_argument("--browser", help="Optional installed Chromium executable")
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=800)
    ap.add_argument("--commit", default="UNDECLARED")
    ap.add_argument("--hardware", default="UNDECLARED", help="CPU/GPU/RAM and driver; operator supplied")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        assert metrics([])["average_fps"] is None
        m = metrics([10,20,30,40])
        assert m == {"count":4,"average_fps":40.0,"p50_ms":20,"p95_ms":40,"p99_ms":40,"max_ms":40,"over_33_3ms":1}, m
        print("metrics self-test passed")
        return
    if not args.html or not args.html.is_file() or args.seconds < 1 or args.warmup < 0:
        ap.error("provide an existing HTML file, seconds >= 1 and warmup >= 0")
    from playwright.sync_api import sync_playwright
    path = args.html.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    # Preserve previous evidence and require distinct output directories.
    if (out/"evidence.json").exists():
        ap.error("output already contains evidence.json; use a new --out")
    profile = (args.profile or out/"profile").resolve()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(path.parent))
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    server = Server(("127.0.0.1", args.port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    report = {"task":"QA-002", "commit":args.commit, "build":str(path),
              "build_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
              "os":platform.platform(), "machine":platform.machine(),
              "logical_cpus":os.cpu_count(), "hardware":args.hardware,
              "viewport":[args.width,args.height], "requested_seconds":args.seconds,
              "headless":args.headless,"profile":str(profile),
              "origin":f"http://127.0.0.1:{args.port}", "errors":[], "console_errors":[],
              "status":"INCOMPLETE", "note":"Cadence and inputs only; manual acceptance and actual gameplay require separate evidence."}
    samples = []
    try:
        with sync_playwright() as pw:
            options = dict(headless=args.headless, viewport={"width":args.width,"height":args.height})
            if args.browser: options["executable_path"] = args.browser
            ctx = pw.chromium.launch_persistent_context(str(profile), **options)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.on("pageerror", lambda e: report["errors"].append(str(e)))
            page.on("console", lambda msg: report["console_errors"].append(msg.text) if msg.type == "error" else None)
            page.goto(report["origin"]+"/"+path.name, wait_until="load")
            report["user_agent"] = page.evaluate("navigator.userAgent")
            report["dpr"] = page.evaluate("devicePixelRatio")
            report["renderer"] = page.evaluate("""() => {
              const e=window.engine04 || window.engine05;
              const gl=e?.gl;
              let name=null;
              if(gl){const d=gl.getExtension('WEBGL_debug_renderer_info');name=d?gl.getParameter(d.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);}
              return {reported:e?.state?.()?.renderer??null, gpu:name, note:'null = no known debug hook; operator must verify'};
            }""")
            if not args.headless:
                print("Start the game in the browser now, then follow F01. Capture starts after warmup.",flush=True)
            page.wait_for_timeout(args.warmup*1000)
            page.screenshot(path=str(out/"start.png"))
            page.evaluate("""() => {
              const q=window.__qa002={samples:[],keys:0,pointers:0,hiddenMs:0,hiddenStart:document.hidden?performance.now():null,last:null,active:true};
              document.addEventListener('keydown',e=>{if(q.active&&!e.repeat)q.keys++});
              document.addEventListener('pointerdown',()=>{if(q.active)q.pointers++});
              document.addEventListener('visibilitychange',()=>{if(!q.active)return;const n=performance.now();if(document.hidden)q.hiddenStart=n;else if(q.hiddenStart!==null){q.hiddenMs+=n-q.hiddenStart;q.hiddenStart=null;}q.last=null;});
              function f(t){if(!q.active)return;if(!document.hidden){if(q.last!==null&&t>q.last)q.samples.push(t-q.last);q.last=t;}else q.last=null;requestAnimationFrame(f);}
              requestAnimationFrame(f);
            }""")
            start = time.monotonic()
            next_mark = 120
            while time.monotonic()-start < args.seconds:
                page.wait_for_timeout(500)
                elapsed = time.monotonic()-start
                if elapsed >= next_mark and next_mark < args.seconds:
                    page.screenshot(path=str(out/f"minute-{next_mark//60}.png"))
                    next_mark += 120
            report["elapsed_seconds"] = time.monotonic()-start
            capture = page.evaluate("""() => {const q=window.__qa002;q.active=false;return {samples:q.samples,keys:q.keys,pointers:q.pointers,hiddenMs:q.hiddenMs+(q.hiddenStart===null?0:performance.now()-q.hiddenStart)};}""")
            samples = capture.pop("samples")
            report.update(capture)
            report["frame_metrics"] = metrics(samples)
            page.screenshot(path=str(out/"end.png"))
            report["status"] = "CAPTURED_NOT_GAMEPLAY_PASS"
            ctx.close()
    except Exception as exc:
        report["failure"] = repr(exc)
        raise
    finally:
        report["frame_metrics"] = metrics(samples)
        (out/"evidence.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"frame-times-ms.json").write_text(json.dumps(samples)+"\n")
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
