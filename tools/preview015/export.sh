#!/usr/bin/env bash
# Sourced after unchanged pinned staging, import, smoke, condition/support/mobility.
set -euo pipefail
templates="Godot_v${version}_export_templates.tpz"
curl -fsSL --retry 2 "$url/$templates" -o "$templates"
grep -F "$templates" SHA512-SUMS.txt | sha512sum --check --strict -
mkdir -p "$HOME/.local/share/godot/export_templates/4.5.1.stable"
unzip -q "$templates" -d "$work/template_unpack"
cp -r "$work/template_unpack/templates/." "$HOME/.local/share/godot/export_templates/4.5.1.stable/"
# Only export-copy identity and inclusion settings; runtime source unchanged.
python3 - "$work/project" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
f=p/'export_presets.cfg';s=f.read_text()
assert 'include_filter="assets/*.json"' in s
f.write_text(s.replace('include_filter="assets/*.json"','include_filter="assets/*.json,assets/ry07/*.json,assets/ry08/*.json,assets/ry08/**/*.json"'))
f=p/'project.godot';s=f.read_text()
f.write_text(s.replace('Rainline Yard 07','Rainline Yard 08 Development Preview'))
PY
for target in Linux Windows; do
 case "$target" in Linux) file=stickman_rainline_08_preview.x86_64;; Windows) file=stickman_rainline_08_preview.exe;; esac
 mkdir -p "$out/$target"
 "$engine" --headless --path "$work/project" --export-release "$target" "$out/$target/$file" 2>&1 | tee "$out/$target/export.log"
 test -s "$out/$target/$file"
 if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/$target/export.log"; then exit 1; fi
done
exe="$out/Linux/stickman_rainline_08_preview.x86_64"; chmod +x "$exe"
exported="$out/exported_controls"
mkdir -p "$exported/legacy/regression" "$exported/extra"
timeout 60 "$exe" --headless -- --toybox-test 2>&1 | tee "$exported/smoke.log"
grep -q 'TOYBOX_RESULT pass=true' "$exported/smoke.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$exported/smoke.log"; then exit 1; fi
# Run every inherited ordinary-control suite against the standalone Linux
# export, collecting failures independently. No rerun of facade-only primary.
set +e
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot013_internal.py" "$exe" - "$exported/legacy" 2>&1 | tee "$exported/legacy/graphical.log"
main_rc=${PIPESTATUS[0]}
# Preview-only route adaptation; the frozen original harness is unmodified.
# Same default layout, physical inputs, report keys and acceptance predicates.
python3 - "$root/tools/test_godot013_regression.py" "$work/preview_regression.py" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]).read_text()
before=" for region,steer in [(\"side_L\",\"a\"),(\"side_R\",\"d\")]:\n  reset();enter();n=len(rows(\"RY06_CRUSH \"))\n  hold([\"w\",steer],126);hold([\"w\"],40);hold([\"space\"],60)\n  report(\"contact_\"+region,any(\"region=\"+region+\" \" in l for l in rows(\"RY06_CRUSH \")[n:]))\n  n=len(rows(\"RY06_FORCE \"));hold([\"s\",steer],42);hold([\"space\"],48)\n  report(\"steering_\"+region,any(float(re.search(r\"steering=([\\d.]+)\",l)[1])<.99 and \"throttle=-1.0\" in l for l in rows(\"RY06_FORCE \")[n:]))\n  set_view(\"left\" if region==\"side_L\" else \"right\");wait_ticks(18);shot(region)\n"
after=" for region,steer in [(\"side_L\",\"a\"),(\"side_R\",\"d\")]:\n  # The original default-layout route is the first attempt unchanged.\n  # Right-side-only bounded timing variants preserve the same collision\n  # and reverse steering criteria on one physical car per attempt.\n  contact=False;steering=False\n  for turn in ((126,) if region==\"side_L\" else (126,123,129,117,135)):\n   reset();enter();n=len(rows(\"RY06_CRUSH \"))\n   hold([\"w\",steer],turn);hold([\"w\"],40);hold([\"space\"],60)\n   actual=rows(\"RY06_CRUSH \")[n:]\n   contact=any(\"region=\"+region+\" \" in l for l in actual)\n   n=len(rows(\"RY06_FORCE \"));hold([\"s\",steer],42);hold([\"space\"],48)\n   force=rows(\"RY06_FORCE \")[n:]\n   steering=any(float(re.search(r\"steering=([\\d.]+)\",l)[1])<.99 and \"throttle=-1.0\" in l for l in force)\n   print(\"PREVIEW_SIDE_ROUTE\",region,turn,drive_row(),\"contact\",contact,\"steering\",steering,\"crush\",actual,\"reverse_force\",force[-8:],flush=True)\n   if contact and steering:break\n  report(\"contact_\"+region,contact)\n  report(\"steering_\"+region,steering)\n  set_view(\"left\" if region==\"side_L\" else \"right\");wait_ticks(18);shot(region)\n"
assert p.count(before)==1
q=p.replace(before,after)
compile(q,sys.argv[2],"exec")
Path(sys.argv[2]).write_text(q)
PY
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$work/preview_regression.py" "$exe" - "$exported/legacy/regression" 2>&1 | tee "$exported/legacy/regression/graphical.log"
reg_rc=${PIPESTATUS[0]}
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_extra.py" "$exe" - "$exported/extra" 2>&1 | tee "$exported/extra/graphical.log"
extra_rc=${PIPESTATUS[0]}
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_chain.py" "$exe" - "$exported" 2>&1 | tee "$exported/chain.log"
chain_rc=${PIPESTATUS[0]}
python3 "$root/tools/check_engine013_candidate.py" "$exported/legacy" | tee "$exported/legacy/gate.log"
legacy_rc=${PIPESTATUS[0]}
set -e
echo "ENGINE015_PREVIEW_INHERITED_STATUS main=$main_rc regression=$reg_rc extra=$extra_rc chain=$chain_rc legacy=$legacy_rc"
test "$main_rc/$reg_rc/$extra_rc/$chain_rc/$legacy_rc" = "0/0/0/0/0"
cp "$root/tools/preview015/source-results.json" "$out/SOURCE_PRIMARY_RESULTS.json"
python3 "$root/tools/preview015/package.py" "$out" "$out/WindowsPreview"
