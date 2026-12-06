#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
out="$root/builds/engine014-foundation"
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/project/assets" "$work/bin" "$work/source"
cp -r native/toybox/. "$work/project/"
sed -i 's|res://toybox.tscn|res://yard07.tscn|; s|0.6C Physics Feel|Rainline Yard 07|' "$work/project/project.godot"
# Copy exact source blobs from pinned departmental commits; do not merge worker branches.
art=5d50b449b4a85f4f58ad4a101c3e3febe7545f19
game=c52670ab87c7d7b7d504c4718d49954b846ecf17
sim=b146a7dee7fe3da55b1525120c56f8ae66873802
motion=d21c1befc75cc5bec7937eacf60605d7059b93c3
combat=365370afe523c475620e1acc484d294a56c5171f
art6=00a9b6bb26f82187b3f528608cf9e09bf12cc237
sim5=f827cd47dc5435fcbc9c04920d3a7e506b3bfc60
gp3=495603bf6235a733bbd23d4e29d39f250baf4c68
art7=ed27ff13d34f04a7d9c21c37b72a638f466b8163
for ref in "$art" "$game" "$sim" "$motion" "$combat" "$art6" "$sim5" "$gp3" "$art7"; do git fetch --no-tags origin "$ref"; done
git archive "$art" assets/art/characters/equipment assets/art/characters/expressions assets/art/vehicles/damage assets/art/world/destruction | tar -x -C "$work/source"
git archive "$motion" assets/art/characters/motion | tar -x -C "$work/source"
git archive "$art6" assets/art/characters/motion/ART-006_motion.json assets/art/characters/injury assets/art/effects/ART-006 assets/art/_delivery/ART-006/manifest.json | tar -x -C "$work/source"
git archive "$art7" assets/art/_delivery/ART-007/manifest.json assets/art/vehicles/damage/ART-007 assets/art/characters/injury/ART-007 assets/art/characters/equipment/ART-007 assets/art/characters/motion/ART-007_motion.json assets/art/characters/motion/ART-007_action_bindings.json | tar -x -C "$work/source"
git archive "$game" data/gameplay | tar -x -C "$work/source"
git archive "$combat" data/gameplay/combat_v1 | tar -x -C "$work/source"
# Read exact pinned blob (no archive substitution or text conversion).
git cat-file blob "$combat:data/gameplay/combat_v1/rules.json" > "$work/source/data/gameplay/combat_v1/rules.json"
sha256sum "$work/source/data/gameplay/combat_v1/rules.json"
node "$work/source/data/gameplay/combat_v1/tests.cjs"
git archive "$sim" data/simulation/sim004 | tar -x -C "$work/source"
git archive "$sim5" data/simulation/sim005 | tar -x -C "$work/source"
git archive "$gp3" data/gameplay/combat_v2 | tar -x -C "$work/source"
node "$work/source/data/simulation/sim005/v0.1.0/validate.cjs"
node "$work/source/data/gameplay/combat_v2/tests.cjs"
python3 - "$work" "$root" <<'PY'
import json,hashlib,sys,shutil
from pathlib import Path
w=Path(sys.argv[1]); root=Path(sys.argv[2]); dest=w/'project/assets'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for path in ['assets/art/characters/stickman_base.glb','assets/art/vehicles/sedan.glb']:
 p=root/path; meta=json.loads(p.with_suffix('.delivery.json').read_text()); assert sha(p)==meta['sha256'];shutil.copy(p,dest/p.name); print('ASSET_VERIFIED',p.name,sha(p))
names=['toy_wall_intact','toy_wall_fragments','front_bumper_fixture','ridge_helmet','harbour_guard','pulse_cuff_L','angry','dazed']
for name in names:
 p=next((w/'source/assets/art').rglob(name+'.glb'));meta=json.loads(p.with_suffix('.delivery.json').read_text());assert sha(p)==meta['sha256'];shutil.copy(p,dest/p.name);print('ASSET_VERIFIED',p.name,sha(p))
for path in ['data/gameplay/catalog.json','data/simulation/sim004/v0.1.0/opponent_archetypes.json']:
 p=w/'source'/path;shutil.copy(p,dest/p.name);print('DATA_PINNED',p.name,sha(p))
p=w/"source/assets/art/characters/motion/ART-005_motion.json"
assert sha(p)=="ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a"
assert json.loads(p.read_text())["source_rig"]["sha256"]==sha(dest/"stickman_base.glb")
shutil.copy(p,dest/"motion_pack.json");print("MOTION_VERIFIED",sha(p))
p=w/"source/data/gameplay/combat_v1/rules.json"
meta=json.loads((p.parent/"manifest.json").read_text())
record=next(x for x in meta["files"] if x["path"].endswith("/rules.json"))
assert len(p.read_bytes())==record["bytes"] and sha(p)==record["sha256"], (len(p.read_bytes()),sha(p),record)
shutil.copy(p,dest/"combat_rules.json");print("COMBAT_RULES_VERIFIED",sha(p))
meta=json.loads((w/"source/assets/art/_delivery/ART-006/manifest.json").read_text())
for a in meta["assets"]:
 p=w/"source"/a["path"]; assert sha(p)==a["sha256"];shutil.copy(p,dest/p.name);print("ART006_VERIFIED",p.name,sha(p))
p=w/"source/data/gameplay/combat_v2/rules.json"
record=next(x for x in json.loads((p.parent/"manifest.json").read_text())["files"] if x["path"].endswith("/rules.json"))
assert sha(p)==record["sha256"] and len(p.read_bytes())==record["bytes"]
shutil.copy(p,dest/"gp003_rules.json");print("GP003_VERIFIED",sha(p))
p=w/"source/data/simulation/sim005/v0.1.0/policies.json"
assert sha(p)==(p.parent/"SHA256SUMS").read_text().splitlines()[0].split()[0]
shutil.copy(p,dest/"sim005_policies.json");print("SIM005_VERIFIED",sha(p))
meta=json.loads((w/"source/assets/art/_delivery/ART-007/manifest.json").read_text())
count=0
for a in meta["files"]:
 p=w/"source"/a["path"]
 if not p.exists() or p.name=="manifest.json" or p.name.endswith(".delivery.json"):continue
 if p.suffix==".glb" or p.name in ["ART-007_motion.json","ART-007_action_bindings.json","ART-007_injury_map.json","sedan_damage_map.json"]:
  assert sha(p)==a["sha256"] and p.stat().st_size==a["bytes"];shutil.copy(p,dest/p.name);count+=1;print("ART007_VERIFIED",p.name,sha(p))
assert count==25,count
expected={'punch':'c320dd30d4a9e70056d34366f5e53ece7cfa4611a92c38004092285970ff4dd8','guard':'87436ba17b055cb58a62bc2456a7b8f704b04ab0d7066f060680bad55ff79a64','fall':'c9c04d6b6028be1d5187c458882fd2b39a8257d5aa50909609325284be41ae9c','wood':'141f35a3166d5e22d09e8340a9f8ef99ad9f8f1d3db9e20a657223bd804863e0','pickup':'953b28b1e00d6d868618a6c1ec24caa200986b612a6ee39d8e591b3a27c8677a','shop':'67f051bfae3c51db7aea70472b4898dc3d161466191e46ad4b4a12d661863a8c','toy':'8ed8730ec867b010e3624c409033849e242cf29e039c8c60ecf444510f52b383','car_heavy':'2f4a71ff6b3d67a20a59d326abfdb3fd80ea784d85137ca1b13c9009ca4506fc'}
for a in json.loads((w/"project/audio/yard_audio_manifest.json").read_text()):
 p=w/"project/audio"/Path(a["path"]).name;assert sha(p)==a["sha256"];print("YARD_AUDIO_VERIFIED",p.name,sha(p))
for a in json.loads((w/"project/audio/ry02/manifest.json").read_text())["files"]:
 p=w/"project/audio/ry02"/Path(a["path"]).name;assert sha(p)==a["sha256"] and len(p.read_bytes())==a["length"];print("AUDIO005_VERIFIED",p.name,sha(p))
for name,h in expected.items():
 p=w/'project/audio'/(name+'.wav'); assert sha(p)==h;print('AUDIO_VERIFIED',name,h)
PY

# Exact add-only blobs from reviewed PRs already pinned in current lead source.
sha256sum -c assets/art/_delivery/ART-008/SHA256SUMS
sha256sum -c assets/art/_delivery/ART-009/SHA256SUMS
cp -r data/gameplay/combat_v3 "$work/source/data/gameplay/"
cp -r data/simulation/sim006 "$work/source/data/simulation/"
node "$work/source/data/gameplay/combat_v3/tests.cjs"
node "$work/source/data/simulation/sim006/v0.1.0/validate.cjs"
python3 - "$work" "$root" <<'PY'
import json,hashlib,sys,shutil
from pathlib import Path
w,root=map(Path,sys.argv[1:]); dest=w/'project/assets'
def copy(p,name=None):shutil.copy(root/p,dest/(name or Path(p).name))
for p in (root/'assets/art/vehicles/damage/ART-008').iterdir():
 if p.suffix in ('.glb','.json'):copy(p.relative_to(root))
for p in (root/'assets/art/characters/ART-009').iterdir():
 if p.suffix in ('.glb','.json'):copy(p.relative_to(root))
for p in (root/'assets/art/characters/motion/ART-009').glob('*.json'):copy(p.relative_to(root))
copy('data/gameplay/combat_v3/rules.json','gp004_rules.json')
copy('data/simulation/sim006/v0.1.0/policies.json','sim006_policies.json')
copy('assets/audio/_delivery/AUDIO-006/runtime_manifest.json','audio006_manifest.json')
print('ENGINE013_PINNED_ART_RUNTIME',len(list(dest.glob('*.glb'))),'GLBs')
PY
# Reproduce new WAV pairs without needing the prior AUDIO005 ZIP or modifying
# departmental source. Admit only exact bytes matching delivered manifest.
python3 -m venv "$work/audioenv"
"$work/audioenv/bin/pip" -q install numpy==2.3.5 scipy==1.17.0 soundfile==0.13.1
"$work/audioenv/bin/python" - "$root" "$work" <<'PY'
import sys,hashlib,json,shutil
from pathlib import Path
root,w=map(Path,sys.argv[1:]); original=root/'assets/audio/_delivery/AUDIO-006/generate_audio.py'
source=original.read_text().split('# verify exact old archive and reuse select variants',1)[0]
assert len(source)>1000 and 'sf.write' in source
generated=w/'audio_source'
sys.argv=[str(original),str(generated),str(w/'unused.zip')]
exec(compile(source,str(original),'exec'),{'__name__':'__main__'})
manifest=json.loads((root/'assets/audio/_delivery/AUDIO-006/runtime_manifest.json').read_text())
out=w/'project/audio/ry06';out.mkdir(parents=True,exist_ok=True)
for a in manifest['new_assets']:
 for key in ('source','runtime'):
  p=generated/a[key+'_path']; actual=hashlib.sha256(p.read_bytes()).hexdigest()
  assert actual==a[key+'_sha256'],(p,actual,a[key+'_sha256'])
 shutil.copy(generated/a['runtime_path'],out/Path(a['runtime_path']).name)
print('AUDIO006_RUNTIME_EXACT',len(manifest['new_assets']))
PY

# Exact new specialist commits; selectively archive reviewed delivery roots, not whole branches.
gp5=959f10f23a0cb8d5fd56f562520de7af0f8200fa
sim7=b0fb1158eb2a31b37f90c02253359c1c2de7d783
art10=cc5faae16bf40ae6591e68f9887ccf2226f4c521
art11=142dc7cbdf1a3cb72dc37ede305269c6c5186df0
audio7=b1ca4ab9daef9e5a44cf77d08cbe4e9624e34324
for ref in "$gp5" "$sim7" "$art10" "$art11" "$audio7"; do git fetch --no-tags origin "$ref"; done
git archive "$gp5" data/gameplay/combat_v4 | tar -x -C "$work/source"
git archive "$sim7" data/simulation/sim007 | tar -x -C "$work/source"
git archive "$art10" assets/art/_delivery/ART-010 assets/art/characters/ART-010 assets/art/characters/motion/ART-010 assets/art/effects/ART-010 | tar -x -C "$work/source"
git archive "$art11" assets/art/_delivery/ART-011 assets/art/characters/injury/ART-011 assets/art/vehicles/damage/ART-011 assets/art/world/destruction/ART-011 | tar -x -C "$work/source"
git archive "$audio7" assets/audio/_delivery/AUDIO-007 | tar -x -C "$work/source"
mkdir -p "$work/source/assets/art/vehicles/damage"
cp -r assets/art/vehicles/damage/ART-008 "$work/source/assets/art/vehicles/damage/"
(cd "$work/source" && sha256sum -c assets/art/_delivery/ART-010/SHA256SUMS && sha256sum -c assets/art/_delivery/ART-011/SHA256SUMS)
node "$work/source/data/gameplay/combat_v4/tests.cjs" | tee "$out/gp005.json"
node "$work/source/data/simulation/sim007/v0.1.0/validate.cjs" | tee "$out/sim007.json"
python3 - "$work" <<'PY'
import json,hashlib,sys,shutil
from pathlib import Path
w=Path(sys.argv[1]); src=w/'source'; dest=w/'project/assets/ry07'; dest.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((src/'data/gameplay/combat_v4/manifest.json').read_text())
for row in manifest['files']:
 p=src/row['path']
 assert sha(p)==row['sha256'],p
for rel in ['assets/art/characters/ART-010','assets/art/characters/motion/ART-010','assets/art/effects/ART-010','assets/art/characters/injury/ART-011','assets/art/vehicles/damage/ART-011','assets/art/world/destruction/ART-011']:
 for p in (src/rel).iterdir():
  if p.suffix in ('.glb','.json'):
   assert not (dest/p.name).exists(),p
   shutil.copy(p,dest/p.name)
for rel,name in [('data/gameplay/combat_v4/rules.json','gp005_rules.json'),('data/simulation/sim007/v0.1.0/policies.json','sim007_policies.json'),('assets/audio/_delivery/AUDIO-007/runtime_manifest.json','audio007_manifest.json')]:
 shutil.copy(src/rel,dest/name)
print('RY07_PINNED_ART_GLBS',len(list(dest.glob('*.glb'))))
assert len(list(dest.glob('*.glb')))==34
PY
# Reproduce only new original audio bytes; use inherited bank for old cues. No
# regenerated data may enter runtime unless it exactly matches delivered hashes.
"$work/audioenv/bin/python" - "$work" <<'PY'
import sys,hashlib,json,shutil
from pathlib import Path
w=Path(sys.argv[1]); src=w/'source'; original=src/'assets/audio/_delivery/AUDIO-007/generate_audio.py'
source=original.read_text().split('old_bytes=OLD.read_bytes()',1)[0]
assert len(source)>1000 and 'sf.write' in source
generated=w/'audio007_source'
sys.argv=[str(original),str(generated),str(w/'unused.zip')]
exec(compile(source,str(original),'exec'),{'__name__':'__main__'})
manifest=json.loads((src/'assets/audio/_delivery/AUDIO-007/runtime_manifest.json').read_text())
dest=w/'project/audio/ry07';dest.mkdir(parents=True,exist_ok=True)
assert len(manifest['new_assets'])==65
for row in manifest['new_assets']:
 for key in ('source','runtime'):
  p=generated/row[key+'_path']
  actual=hashlib.sha256(p.read_bytes()).hexdigest()
  assert actual==row[key+'_sha256'],(p,actual,row[key+'_sha256'])
 shutil.copy(generated/row['runtime_path'],dest/Path(row['runtime_path']).name)
print('RY07_AUDIO_EXACT',len(manifest['new_assets']))
PY

if [ -f "$root/tools/test_godot015_stage.sh" ]; then
  bash "$root/tools/test_godot015_stage.sh" "$root" "$work" "$out" 2>&1 | tee "$out/engine015-stage.log"
fi

version=4.5.1-stable
url="https://github.com/godotengine/godot-builds/releases/download/$version"
editor="Godot_v${version}_linux.x86_64.zip"
cd "$work"
curl -fsSL --retry 2 "$url/SHA512-SUMS.txt" -o SHA512-SUMS.txt
curl -fsSL --retry 2 "$url/$editor" -o "$editor"
grep -F "$editor" SHA512-SUMS.txt | sha512sum --check --strict -
unzip -q "$editor" -d bin
engine="$work/bin/Godot_v${version}_linux.x86_64"
chmod +x "$engine"
"$engine" --headless --path "$work/project" --editor --import --quit 2>&1 | tee "$out/import.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/import.log"; then exit 1; fi
if [ -d "$work/project/assets/ry08" ]; then
  python3 - "$work/project" <<'PY'
import re,sys
from pathlib import Path
p=Path(sys.argv[1]);assets=list((p/'assets/ry08').rglob('*.glb'))
assert len(assets)==34
for asset in assets:
 remap=asset.with_suffix('.glb.import')
 assert remap.is_file(),remap
 match=re.search(r'^path="res://([^"]+)"',remap.read_text(),re.M)
 assert match and (p/match.group(1)).is_file(),asset
print('ENGINE015_GODOT_IMPORT_PASS',len(assets))
PY
fi
timeout 60 "$engine" --headless --path "$work/project" -- --toybox-test 2>&1 | tee "$out/runtime.log"
grep -q 'TOYBOX_RESULT pass=true' "$out/runtime.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/runtime.log"; then exit 1; fi
"$engine" --headless --path "$work/project" --script res://test_yard06_condition.gd 2>&1 | tee "$out/condition.log"
grep -q 'RY06_FOUNDATION_RESULT passed=26 total=26' "$out/condition.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/condition.log"; then exit 1; fi

"$engine" --headless --path "$work/project" --script res://test_yard07_support.gd 2>&1 | tee "$out/support.log"
grep -q 'RY07_SUPPORT_RESULT passed=8 total=8' "$out/support.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/support.log"; then exit 1; fi
if [ -f "$work/project/test_yard08_mobility.gd" ]; then
  "$engine" --headless --path "$work/project" --script res://test_yard08_mobility.gd 2>&1 | tee "$out/mobility08.log"
  grep -q 'RY08_MOBILITY_RESULT passed=12 total=12' "$out/mobility08.log"
  if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/mobility08.log"; then exit 1; fi
fi

# Stage-specific actual normal-input proof; not a release or full acceptance.
mkdir -p "$out/yard07"
set +e
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_controls.py" "$engine" "$work/project" "$out/yard07" 2>&1 | tee "$out/yard07/graphical.log"
slice_rc=${PIPESTATUS[0]}
set -e
if [ "${ENGINE014_FULL:-0}" = 1 ]; then
  # Execute the existing exact 23 + 36 check harnesses against Yard07, not Yard06.
  # Collect independent failures rather than hiding them after an earlier red gate.
  mkdir -p "$out/legacy/regression"
  set +e
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot013_internal.py" "$engine" "$work/project" "$out/legacy" 2>&1 | tee "$out/legacy/graphical.log"
  legacy_main=${PIPESTATUS[0]}
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot013_regression.py" "$engine" "$work/project" "$out/legacy/regression" 2>&1 | tee "$out/legacy/regression/graphical.log"
  legacy_regression=${PIPESTATUS[0]}
  python3 "$root/tools/check_engine013_candidate.py" "$out/legacy" | tee "$out/legacy/gate.log"
  legacy_gate=${PIPESTATUS[0]}
  set -e
  mkdir -p "$out/extra"
  set +e
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_extra.py" "$engine" "$work/project" "$out/extra" 2>&1 | tee "$out/extra/graphical.log"
  extra_rc=${PIPESTATUS[0]}
  set -e
  set +e
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_chain.py" "$engine" "$work/project" "$out" 2>&1 | tee "$out/chain.log"
  chain_rc=${PIPESTATUS[0]}
  set -e
  echo "ENGINE014_FULL_SOURCE_STATUS slice=$slice_rc legacy_main=$legacy_main legacy_regression=$legacy_regression legacy_gate=$legacy_gate extra=$extra_rc chain=$chain_rc"
  if [ "$slice_rc" != 0 ] || [ "$legacy_main" != 0 ] || [ "$legacy_regression" != 0 ] || [ "$legacy_gate" != 0 ] || [ "$extra_rc" != 0 ] || [ "$chain_rc" != 0 ]; then exit 1; fi
  python3 "$root/tools/check_engine014_candidate.py" "$out" source
  echo 'ENGINE014_FULL_SOURCE_REGRESSION_PASS (standalone export and creative gates pending)'
  if [ "${ENGINE014_EXPORT:-0}" = 1 ]; then
    source "$root/tools/export_engine014_candidate.sh"
  fi
elif [ "${ENGINE014_EXTRA:-0}" = 1 ]; then
  mkdir -p "$out/extra"
  set +e
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_extra.py" "$engine" "$work/project" "$out/extra" 2>&1 | tee "$out/extra/graphical.log"
  extra_rc=${PIPESTATUS[0]}
  set -e
  echo "ENGINE014_TARGETED_STATUS slice=$slice_rc extra=$extra_rc"
  if [ "$slice_rc" != 0 ] || [ "$extra_rc" != 0 ]; then exit 1; fi
  echo 'ENGINE014_EXTRA_SOURCE_GATE_PASS (full inherited and export regression still required)'
elif [ "${ENGINE014_CHAIN:-0}" = 1 ]; then
  set +e
  xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_chain.py" "$engine" "$work/project" "$out" 2>&1 | tee "$out/chain.log"
  chain_rc=${PIPESTATUS[0]}
  set -e
  echo "ENGINE014_CHAIN_SOURCE_STATUS slice=$slice_rc chain=$chain_rc"
  if [ "$slice_rc" != 0 ] || [ "$chain_rc" != 0 ]; then exit 1; fi
else
  if [ "$slice_rc" != 0 ]; then exit 1; fi
  echo 'ENGINE014_INITIAL_SLICE_GATE_PASS (not full Yard07 acceptance)'
fi
