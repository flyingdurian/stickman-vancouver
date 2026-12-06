#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
out="$root/builds/engine011b"
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/project/assets" "$work/bin" "$work/source"
cp -r native/toybox/. "$work/project/"
sed -i 's|res://toybox.tscn|res://yard04.tscn|; s|0.6C Physics Feel|Rainline Yard 04|' "$work/project/project.godot"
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
version=4.5.1-stable
url="https://github.com/godotengine/godot-builds/releases/download/$version"
editor="Godot_v${version}_linux.x86_64.zip"
templates="Godot_v${version}_export_templates.tpz"
cd "$work"
curl -fsSL --retry 2 "$url/SHA512-SUMS.txt" -o SHA512-SUMS.txt
for file in "$editor" "$templates"; do
 curl -fsSL --retry 2 "$url/$file" -o "$file"
 grep -F "$file" SHA512-SUMS.txt | sha512sum --check --strict -
done
unzip -q "$editor" -d bin
engine="$work/bin/Godot_v${version}_linux.x86_64"
chmod +x "$engine"
mkdir -p "$HOME/.local/share/godot/export_templates/4.5.1.stable"
unzip -q "$templates" -d "$work/template_unpack"
cp -r "$work/template_unpack/templates/." "$HOME/.local/share/godot/export_templates/4.5.1.stable/"
"$engine" --headless --path "$work/project" --editor --import --quit 2>&1 | tee "$out/import.log"
if grep -E 'SCRIPT ERROR|Parse Error' "$out/import.log"; then exit 1; fi
timeout 60 "$engine" --headless --path "$work/project" -- --toybox-test 2>&1 | tee "$out/runtime.log"
grep -q 'TOYBOX_RESULT pass=true' "$out/runtime.log"
if grep -E 'SCRIPT ERROR|Parse Error' "$out/runtime.log"; then exit 1; fi
for target in Linux Windows; do
 case "$target" in Linux) file=stickman_rainline_04.x86_64;; Windows) file=stickman_rainline_04.exe;; Web) file=index.html;; esac
 mkdir -p "$out/$target"
 "$engine" --headless --path "$work/project" --export-release "$target" "$out/$target/$file" 2>&1 | tee "$out/$target/export.log"
 test -s "$out/$target/$file"
done
cd "$out"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
cat SHA256SUMS
