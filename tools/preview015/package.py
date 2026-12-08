#!/usr/bin/env python3
"""Separate Director-authorized development preview; not full-release gate."""
import hashlib,json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from package_engine014_windows import verify_embedded_pe,require,digest
out,dest=map(Path,sys.argv[1:3])
source="f1392cb2c959360d66687bed69611dbcc7fdfe24"
baseline=json.loads((out/"SOURCE_PRIMARY_RESULTS.json").read_text())
failed={"freeplay8_character_facade_release","freeplay8_character_facade_transit","freeplay8_facade_sector_roundtrip"}
require(baseline["source"]==source and baseline["run"]==47860751887,"wrong source primary evidence")
r=baseline["results"]
require(len(r)==75 and all(type(v) is bool for v in r.values()) and {k for k,v in r.items() if not v}==failed,"unexpected primary result")
root=out/"exported_controls"
checks={
"main":("legacy/controls-results.json",23,[]),
"regression":("legacy/regression/controls-results.json",36,[]),
"extra":("extra/controls-results.json",8,["actual_moving_underbody_scrape","actual_three_wheel_limp","actual_two_wheel_limp_no_boost","clean_exit","optional_mark_real_injury_exclusive_toggle","right_detached_hub_visual","right_severe_wheel_detach","strict_diagnostics"]),
"chain":("kinetic-chain-results.json",5,["character_or_debris_module_damage","character_or_debris_vehicle_damage","single_vehicle_damage_authority","clean_exit","strict_diagnostics"])}
summaries={}
for name,(rel,n,keys) in checks.items():
 p=root/rel;d=json.loads(p.read_text())
 require(isinstance(d,dict) and len(d)>=n and all(v is True for v in d.values()) and all(d.get(k) is True for k in keys),f"preview inherited gate failed: {name}")
 summaries[name]={"passed":len(d),"total":len(d),"evidence_sha256":digest(p)}
exe=out/"Windows"/"stickman_rainline_08_preview.exe"
require(not list(exe.parent.glob("*.pck")) and not list(exe.parent.glob("*.dll")),"unexpected external runtime dependencies")
pe=verify_embedded_pe(exe);sha=digest(exe)
limitations=["Character-driven masonry fracture and passage not demonstrated; persistent settled facade contacts prevent safe sector reload.","All three original acceptance tests remain failed and open; no waiver for full release.","Native Windows execution, listening quality, hardware performance and independent QA pending.","Development test yard; not the production city. No creative sign-off."]
manifest={"title":"STICKMAN: VANCOUVER — Rainline Yard 08 Development Preview","status":"PRIVATE DEVELOPMENT PREVIEW — full release HOLD; independent QA pending","source":source,"source_primary":baseline,"inherited_exported_linux":summaries,"engine":pe,"executable":{"name":exe.name,"bytes":exe.stat().st_size,"sha256":sha},"limitations":limitations}
readme=f"""STICKMAN: VANCOUVER — RAINLINE YARD 08 DEVELOPMENT PREVIEW
PRIVATE DEVELOPMENT PREVIEW — NOT FULL RELEASE
Source: {source}
Extract to a local folder and run {exe.name} after independent QA handoff.
Unsigned Windows x64 executable with embedded PCK. Verify SHA256SUMS.
Press F1 for the in-game keyboard overlay. WASD move/drive; Escape quit.
Try ordinary combat, grappling, aerial attacks, equipment, car damage, handling,
audio, ground slam/dent and recoverable controls. Fixtures are optional tests.
Known limitations:
"""+"\n".join("- "+x for x in limitations)+"\n"
dest.mkdir(parents=True,exist_ok=True)
package=dest/f"STICKMAN_VANCOUVER_Rainline_Yard_08_DEV_PREVIEW_{source[:12]}_Windows.zip"
tmp=package.with_suffix(".zip.tmp")
try:
 with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  z.write(exe,exe.name)
  z.writestr("README.txt",readme)
  z.writestr("SHA256SUMS",f"{sha}  {exe.name}\n")
  z.writestr("CANDIDATE_MANIFEST.json",json.dumps(manifest,indent=2)+"\n")
 with zipfile.ZipFile(tmp) as z:
  require(z.testzip() is None,"ZIP CRC error")
  require(set(z.namelist())=={exe.name,"README.txt","SHA256SUMS","CANDIDATE_MANIFEST.json"},"unexpected files")
  with z.open(exe.name) as f: require(hashlib.file_digest(f,"sha256").hexdigest()==sha,"payload SHA mismatch")
 tmp.replace(package)
finally:
 if tmp.exists():tmp.unlink()
print("ENGINE015_PREVIEW_PACKAGE",package.name,"sha256="+digest(package),"exe_sha256="+sha,"embedded_pck_bytes="+str(pe["embedded_pck_bytes"]))
