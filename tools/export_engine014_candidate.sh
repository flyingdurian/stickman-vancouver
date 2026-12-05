#!/usr/bin/env bash
# Sourced only at the end of the source gate. Exact final revision required.
set -euo pipefail
test "${ENGINE014_FULL:-0}" = 1
test -n "${ENGINE014_APPROVED_SOURCE:-}"
test "$(git -C "$root" rev-parse HEAD)" = "$ENGINE014_APPROVED_SOURCE"
python3 "$root/tools/check_engine014_candidate.py" "$out" source
templates="Godot_v${version}_export_templates.tpz"
curl -fsSL --retry 2 "$url/$templates" -o "$templates"
grep -F "$templates" SHA512-SUMS.txt | sha512sum --check --strict -
mkdir -p "$HOME/.local/share/godot/export_templates/4.5.1.stable"
unzip -q "$templates" -d "$work/template_unpack"
cp -r "$work/template_unpack/templates/." "$HOME/.local/share/godot/export_templates/4.5.1.stable/"
# Ensure runtime manifests in nested asset directory are included.
python3 - "$work/project/export_presets.cfg" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
assert 'include_filter="assets/*.json"' in s
p.write_text(s.replace('include_filter="assets/*.json"','include_filter="assets/*.json,assets/ry07/*.json"'))
PY
for target in Linux Windows; do
 case "$target" in Linux) file=stickman_rainline_07.x86_64;; Windows) file=stickman_rainline_07.exe;; esac
 mkdir -p "$out/$target"
 "$engine" --headless --path "$work/project" --export-release "$target" "$out/$target/$file" 2>&1 | tee "$out/$target/export.log"
 test -s "$out/$target/$file"
 if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$out/$target/export.log"; then exit 1; fi
done
exe="$out/Linux/stickman_rainline_07.x86_64"; chmod +x "$exe"
exported="$out/exported_controls"
mkdir -p "$exported/yard07" "$exported/legacy/regression" "$exported/extra"
timeout 60 "$exe" --headless -- --toybox-test 2>&1 | tee "$exported/smoke.log"
grep -q 'TOYBOX_RESULT pass=true' "$exported/smoke.log"
if grep -E 'SCRIPT ERROR|Parse Error|^ERROR:' "$exported/smoke.log"; then exit 1; fi
for spec in "test_godot014_controls.py:yard07" "test_godot013_internal.py:legacy" "test_godot013_regression.py:legacy/regression" "test_godot014_extra.py:extra"; do
 tool="${spec%%:*}"; folder="${spec#*:}"
 xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/$tool" "$exe" - "$exported/$folder" 2>&1 | tee "$exported/$folder/graphical.log"
done
# Replay the actual detached-debris chain gate on the standalone executable.
xvfb-run -a -s '-screen 0 960x540x24 -ac' python3 "$root/tools/test_godot014_chain.py" "$exe" - "$exported" 2>&1 | tee "$exported/chain.log"
python3 "$root/tools/check_engine014_candidate.py" "$exported" exported_linux
printf '%s\n' "$ENGINE014_APPROVED_SOURCE" > "$out/CANDIDATE_SOURCE"
python3 "$root/tools/package_engine014_windows.py" "$out" "$out/WindowsCandidate" "$ENGINE014_APPROVED_SOURCE"
echo 'ENGINE014_EXPORT_ENGINEERING_PASS (native Windows and human listening/soak pending)'
