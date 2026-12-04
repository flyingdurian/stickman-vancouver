#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
out="$root/builds/engine010"
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/project/assets" "$work/bin" "$work/source"
cp -r native/toybox/. "$work/project/"
sed -i 's|res://toybox.tscn|res://yard02.tscn|; s|0.6C Physics Feel|Rainline Yard 02|' "$work/project/project.godot"
# Copy exact source blobs from pinned departmental commits; do not merge worker branches.
art=5d50b449b4a85f4f58ad4a101c3e3febe7545f19
game=c52670ab87c7d7b7d504c4718d49954b846ecf17
sim=b146a7dee7fe3da55b1525120c56f8ae66873802
motion=d21c1befc75cc5bec7937eacf60605d7059b93c3
combat=365370afe523c475620e1acc484d294a56c5171f
for ref in "$art" "$game" "$sim" "$motion" "$combat"; do git fetch --no-tags origin "$ref"; done
git archive "$art" assets/art/characters/equipment assets/art/characters/expressions assets/art/vehicles/damage assets/art/world/destruction | tar -x -C "$work/source"
git archive "$motion" assets/art/characters/motion | tar -x -C "$work/source"
git archive "$game" data/gameplay | tar -x -C "$work/source"
git archive "$combat" data/gameplay/combat_v1 | tar -x -C "$work/source"
# Read exact pinned blob (no archive substitution or text conversion).
git cat-file blob "$combat:data/gameplay/combat_v1/rules.json" > "$work/source/data/gameplay/combat_v1/rules.json"
sha256sum "$work/source/data/gameplay/combat_v1/rules.json"
node "$work/source/data/gameplay/combat_v1/tests.cjs"
git archive "$sim" data/simulation/sim004 | tar -x -C "$work/source"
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
assert sha(p)=="3fab3179c363a40a9434d4f4f036eda07ce286f0054735aa66f421b92d8260", (str(p),len(p.read_bytes()),sha(p))
shutil.copy(p,dest/"combat_rules.json");print("COMBAT_RULES_VERIFIED",sha(p))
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
 case "$target" in Linux) file=stickman_rainline_02.x86_64;; Windows) file=stickman_rainline_02.exe;; Web) file=index.html;; esac
 mkdir -p "$out/$target"
 "$engine" --headless --path "$work/project" --export-release "$target" "$out/$target/$file" 2>&1 | tee "$out/$target/export.log"
 test -s "$out/$target/$file"
done
cd "$out"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
cat SHA256SUMS
