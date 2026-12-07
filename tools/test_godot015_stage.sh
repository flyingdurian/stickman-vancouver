#!/usr/bin/env bash
# Yard08 admission gate: exact specialist bytes, reference replay, asset staging.
# Runs inside the inherited source harness; not gameplay integration acceptance.
set -euo pipefail
root=$1
work=$2
out=$3
cd "$root"
for checks in \
 assets/art/characters/ART-012/SHA256SUMS \
 assets/art/characters/ART-012/full_rig_variants/SHA256SUMS \
 assets/art/characters/motion/ART-012/SHA256SUMS \
 assets/art/effects/ART-012/SHA256SUMS \
 assets/art/vehicles/damage/ART-013/VEHICLE_SHA256SUMS \
 assets/art/world/destruction/ART-013/ENV_SHA256SUMS \
 assets/art/world/destruction/ART-013/v0.4/SHA256SUMS; do
 sha256sum -c "$checks"
done
(cd data/simulation/sim008/v0.1.0 && sha256sum -c SHA256SUMS)
(cd data/simulation/sim008/ground-v0.1.1 && sha256sum -c SHA256SUMS)
(cd data/simulation/sim008/compatibility-v0.1.2 && sha256sum -c SHA256SUMS)
(cd data/simulation/sim008/facade-sector-v0.1.3 && sha256sum -c SHA256SUMS)
python3 - "$root" "$work" <<'PY'
import hashlib,json,sys,shutil
from pathlib import Path
root,w=map(Path,sys.argv[1:])
src=w/'source'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((root/'data/gameplay/combat_v5/manifest.json').read_text())
for a in manifest['files']:
 p=root/a['path']
 assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
ground=json.loads((root/'data/gameplay/combat_v5/ground-v1.0.1/manifest.json').read_text())
for a in ground['files']:
 p=root/a['path']
 assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
targeted=json.loads((root/'data/gameplay/combat_v5/ground-v1.0.2/manifest.json').read_text())
for a in targeted['files']:
 p=root/a['path']
 assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
facade=json.loads((root/'data/gameplay/combat_v5/facade-v1.0.3/manifest.json').read_text())
for a in facade['files']:
 p=root/a['path']
 assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
binding=json.loads((root/'assets/art/characters/ART-012/integration_binding.json').read_text())
assert sha(w/'project/assets/stickman_base.glb')==binding['source_rig_sha256']
for rel in ['data/gameplay/combat_v5','data/simulation/sim008']:
 shutil.copytree(root/rel,src/rel)
# Preserve relative names; never replace a previously admitted asset.
dest=w/'project/assets/ry08'
paths=['assets/art/characters/ART-012','assets/art/characters/motion/ART-012','assets/art/effects/ART-012','assets/art/vehicles/damage/ART-013','assets/art/world/destruction/ART-013']
count=0
for rel in paths:
 for p in (root/rel).rglob('*'):
  if p.is_file() and p.suffix in ('.glb','.json'):
   target=dest/p.relative_to(root/'assets/art')
   target.parent.mkdir(parents=True,exist_ok=True)
   assert not target.exists(),target
   shutil.copyfile(p,target)
   count+=p.suffix=='.glb'
assert count==51,count
shutil.copyfile(root/'data/simulation/sim008/v0.1.0/policies.json',dest/'sim008_policies.json')
shutil.copyfile(root/'data/gameplay/combat_v5/rules.json',dest/'gp006_rules.json')
shutil.copyfile(root/'data/gameplay/combat_v5/ground-v1.0.1/policy.json',dest/'gp006_ground_policy.json')
shutil.copyfile(root/'assets/audio/_delivery/AUDIO-008/runtime_manifest.json',dest/'audio008_manifest.json')
print('ENGINE015_ART_STAGED',count)
PY
# Replay against the exact final GP006 source; separately retain the earlier
# GP005 draft expected by the inherited SIM007 regression.
git fetch --no-tags origin d65fa81c97c3f50cf589ac7a7846fd8097d73dd1
git cat-file blob d65fa81c97c3f50cf589ac7a7846fd8097d73dd1:data/gameplay/combat_v4/rules.json > "$work/gp005_draft.rules.json"
node "$work/source/data/gameplay/combat_v5/tests.cjs" | tee "$out/gp006.json"
node "$work/source/data/simulation/sim008/v0.1.0/validate.cjs" "$work/gp005_draft.rules.json" | tee "$out/sim008_final_gp006.json"
python3 - "$out" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1])
gp=json.loads((out/'gp006.json').read_text()); sim=json.loads((out/'sim008_final_gp006.json').read_text())
assert gp['passed']==43,gp['passed']
assert sim['cases']==77 and sim['expected_fields']==136 and sim['metamorphic_checks']==170,sim.keys()
assert sim['prior_sim007']['cases']==60 and sim['gp006_direct']==120
print('ENGINE015_REFERENCE_GATE_PASS')
PY
# The inherited gameplay dependencies are staged from their exact pins, not present on the engine branch.
mkdir -p "$work/source/assets/art/characters/motion/ART-012"
cp "$root/assets/art/characters/motion/ART-012/ART-012_action_map.json" "$work/source/assets/art/characters/motion/ART-012/ART-012_action_map.json"
node "$work/source/data/gameplay/combat_v5/ground-v1.0.1/tests.cjs" | tee "$out/gp006_ground.json"
node "$root/data/simulation/sim008/ground-v0.1.1/validate.cjs" "$root/data/gameplay/combat_v5/rules.json" "$root/data/gameplay/combat_v5/reference.cjs" "$root/data/simulation/sim008/v0.1.0/policies.json" "$root/assets/art/world/destruction/ART-013/v0.4/environment_map.json" | tee "$out/sim008_ground.json"
python3 - "$out" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1]); gp=json.loads((out/'gp006_ground.json').read_text()); sim=json.loads((out/'sim008_ground.json').read_text())
assert gp['passed']==51 and sim['cases']==41 and sim['expected_fields']==64 and sim['replay_checks']==41 and sim['planner_comparisons']==18
print('ENGINE015_GROUND_REFERENCE_GATE_PASS')
PY
node "$work/source/data/gameplay/combat_v5/ground-v1.0.2/tests.cjs" | tee "$out/gp006_targeted.json"
node "$root/data/simulation/sim008/compatibility-v0.1.2/validate.cjs" | tee "$out/sim008_targeted.json"
python3 - "$out" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1])
gp=json.loads((out/'gp006_targeted.json').read_text())
sim=json.loads((out/'sim008_targeted.json').read_text())
assert gp['passed']==62 and sim['cases']==34
print('ENGINE015_TARGETED_REFERENCE_GATE_PASS')
PY
mkdir -p "$work/source/assets/art/world/destruction/ART-013/v0.4"
cp "$root/assets/art/world/destruction/ART-013/v0.4/environment_map.json" "$work/source/assets/art/world/destruction/ART-013/v0.4/environment_map.json"
node "$root/data/simulation/sim008/facade-sector-v0.1.3/validate.cjs" | tee "$out/sim008_facade.log"
grep -Fq '69/69 reference vectors, replay, audit and SHA256 verified' "$out/sim008_facade.log"
node "$work/source/data/gameplay/combat_v5/facade-v1.0.3/tests.cjs" | tee "$out/gp006_facade.json"
python3 - "$out/gp006_facade.json" <<'PY'
import json,sys
assert json.load(open(sys.argv[1]))['passed']==66
print('ENGINE015_FACADE_REFERENCE_GATE_PASS')
PY
# Reproduce only new PCM24/16 pairs using the exact delivered source and the
# inherited pinned numerical environment; the prior runtime bank stays intact.
"$work/audioenv/bin/python" - "$root" "$work" <<'PY'
import hashlib,importlib.util,json,sys,tempfile,shutil
from pathlib import Path
root,w=map(Path,sys.argv[1:])
base=root/'assets/audio/_delivery/AUDIO-008'
spec=importlib.util.spec_from_file_location('audio8',base/'generate_audio.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
manifest=json.loads((base/'runtime_manifest.json').read_text())
params={g:(duration,peak,loop) for g,c,duration,peak,gain,bus,priority,loop in m.SPEC}
dest=w/'project/audio/ry08';dest.mkdir(parents=True,exist_ok=False)
assert len(manifest['new_assets'])==71
with tempfile.TemporaryDirectory() as td:
 for a in manifest['new_assets']:
  duration,peak,loop=params[a['cue_label']]
  x=m.synth(a['cue_label'],duration,a['seed'],peak,loop)
  for key,fmt in [('source','PCM_24'),('runtime','PCM_16')]:
   p=Path(td)/'test.wav';m.sf.write(p,x,m.SR,subtype=fmt)
   assert hashlib.sha256(p.read_bytes()).hexdigest()==a[key+'_sha256'],(a['asset_id'],key)
   if key=='runtime':
    target=dest/Path(a['runtime_path']).name
    assert not target.exists(),target
    shutil.copyfile(p,target)
assert len(list(dest.glob('*.wav')))==71
print('ENGINE015_AUDIO_EXACT',71)
PY
echo 'ENGINE015_STAGING_GATE_PASS (runtime binding and creative gates pending)'
