#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=4.5.1-stable
base="https://github.com/godotengine/godot-builds/releases/download/$version"
editor="Godot_v${version}_linux.x86_64.zip"
templates="Godot_v${version}_export_templates.tpz"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
root=$PWD
mkdir -p "$root/builds/engine006-probe" "$work/project" "$work/bin"
cp -r native/physics_probe/. "$work/project/"
mkdir -p "$work/project/assets"
cp assets/art/characters/stickman_base.glb "$work/project/assets/"
cd "$work"
curl --fail --location --retry 2 -o SHA512-SUMS.txt "$base/SHA512-SUMS.txt"
for file in "$editor" "$templates"; do
 curl --fail --location --retry 2 -o "$file" "$base/$file"
 grep -E "[ *]${file//./\\.}$" SHA512-SUMS.txt | sha512sum --check --strict -
done
unzip -q "$editor" -d bin
chmod +x "bin/Godot_v${version}_linux.x86_64"
engine="$work/bin/Godot_v${version}_linux.x86_64"
"$engine" --version | tee "$root/builds/engine006-probe/version.txt"
mkdir -p "$HOME/.local/share/godot/export_templates/4.5.1.stable"
unzip -q "$templates" -d "$work/template_unpack"
cp -r "$work/template_unpack/templates/." "$HOME/.local/share/godot/export_templates/4.5.1.stable/"
"$engine" --headless --path "$work/project" --editor --import --quit 2>&1 | tee "$root/builds/engine006-probe/import.log"
"$engine" --headless --path "$work/project" -- --probe-test 2>&1 | tee "$root/builds/engine006-probe/physics.log"
grep -q 'PROBE_RESULT.*pass=true' "$root/builds/engine006-probe/physics.log"
for target in Linux Windows Web; do
 case "$target" in Linux) file=toybox.x86_64;; Windows) file=toybox.exe;; Web) file=index.html;; esac
 mkdir -p "$root/builds/engine006-probe/$target"
 "$engine" --headless --path "$work/project" --export-release "$target" "$root/builds/engine006-probe/$target/$file" 2>&1 | tee "$root/builds/engine006-probe/$target/export.log"
 test -s "$root/builds/engine006-probe/$target/$file"
done
cd "$root/builds/engine006-probe"
find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
