#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source_sha=f1392cb2c959360d66687bed69611dbcc7fdfe24
git merge-base --is-ancestor "$source_sha" HEAD
# Packaging-only branch; no modifications to source, assets or acceptance harnesses.
python3 - "$source_sha" <<'PY'
import subprocess,sys
expected={'.github/workflows/engine015-preview.yml','tools/preview015/run.sh','tools/preview015/export.sh','tools/preview015/package.py','tools/preview015/source-results.json','tools/preview015/transfer-public.pem'}
actual=set(subprocess.check_output(['git','diff','--name-only',sys.argv[1],'HEAD'],text=True).splitlines())
assert actual==expected,(actual,expected)
PY
# Reuse exact verified staging and headless gates, ending before the ordinary
# primary graphical slice. Its full, unchanged result was recorded at the
# exact source SHA in CI47860751887. Do not rerun facade-only loops.
stage=$(mktemp tools/.preview-stage.XXXXXX)
trap 'rm -f "$stage"' EXIT
python3 - "$stage" <<'PY'
from pathlib import Path
import sys
p=Path('tools/test_godot014_foundation.sh').read_text()
marker='# Stage-specific actual normal-input proof; not a release or full acceptance.'
assert p.count(marker)==1
Path(sys.argv[1]).write_text(p.split(marker)[0]+'\nsource "$root/tools/preview015/export.sh"\n')
PY
bash "$stage"
