# ART-003 — physics-ready interaction props and vehicle animation support

Issue #18, ENGINE-005B #17; contract 0.3. New art-only delivery; ART-002 PR #16 is not replaced. Status: delivered/offline-tested, not integrated or creatively accepted. New IDs and paths are **proposals**, not changes to the registry. Lead owns all runtime decisions.

## Asset registry proposal

| ID | New GLB under `assets/art/world/` | Motion suggestion | Mass class (qualitative only) | Triangles |
|---|---|---|---|---:|
| ART-003A | `interaction_props/traffic_cone.glb` | movable | very_light | 204 |
| ART-003B | `interaction_props/anchored_bollard.glb` | static | anchored | 288 |
| ART-003C | `interaction_props/movable_bin.glb` | movable | light | 252 |
| ART-003D | `interaction_props/lightweight_barrier.glb` | movable | light | 132 |
| ART-003E | `interaction_props/freestanding_bench.glb` | movable | medium | 156 |
| ART-003F | `festival_kit/festival_banner.glb` | static | anchored | 316 |
| ART-003G | `festival_kit/portable_stall.glb` | movable | heavy | 348 |
| ART-003H | `festival_kit/festival_barricade.glb` | movable | medium | 440 |
| ART-003I | `assets/art/vehicles/fixtures/ART-003_pose_fixtures.json` | reference data | n/a | n/a |

Eight single-LOD GLBs, 2,136 triangles total (one of each), no external resources. Ground-center origin `asset_root`, +Y up, +Z forward, metres, muted PBR materials. Every asset has a `.delivery.json` with exact path, source hash, measured bounds, material IDs, root, box proxy sizes/centres in root coordinates and socket transforms where useful. 27 total box proxies; 2–5 per asset. Static bollard/banner versus six movable props are *suggestions*, not gameplay states. No exact mass, inertia, constraints, collision groups, restitution or impulse tuning supplied. Compound boxes simplify gaps; cloth and canopy noncolliding. Bench seat, grip, link, anchor, service/carry sockets are markers, not interaction commands. Bin wheels/lid are static within the mesh. Lead can instance these pieces without requiring a new city map; placement and crowd routes remain lead-owned. No new rig, combat overhaul, engine or registry edits.

## Vehicle numeric fixtures

ART-003I references ART-002 PR #16 commit `2b6cee4da1f1ebefa9fecd57d52901e5fc66eb09` and the exact SHA256s of all three original GLBs and sidecars. Six independent pose states per vehicle: rest, 30° doors, 60° doors, +25° steering with 1 m reference travel, −25° steering with 1 m reference travel, return rest. All four doors are posed together solely to test the hinge convention. Local quaternion xyzw; front `Qy(steer)*Qx(spin)`; rear `Qx(spin)`; +X spin for forward +Z. Door L sign −, R sign +. Original seat/entry transforms and directions copied without change. Door proxy centers and wheel axle directions are numeric expected results. The frames are not a timeline, no prescribed timing, no real-world interaction instructions or gameplay policy. Lead owns animation/IK, occlusion, vehicle permissions, seat transfer and abort behavior. No replacement fleet files included. Integration requires ART-002 assets from PR #16.

## Reproduce / review

With Python, numpy, scipy, trimesh 4.11.1 and matplotlib installed (no repo dependency edits), run from the delivery directory:

```
python build.py REPO_ROOT ART002_ROOT
python validate.py REPO_ROOT ART002_ROOT
python preview.py REPO_ROOT
```

`ART002_ROOT` must contain the existing ART-002 fleet and sidecars (e.g. checkout of PR #16 or extracted original ZIP). `build.py` writes only ART-003 proposed asset paths. `validate.py` reimports with trimesh and independently verifies raw GLB node transforms and poses with scipy Rotation. The contact sheet shows actual reimported geometry, individually framed rather than same-scale. `validation.json` records 569/569 passing offline assertions. `manifest.json` and `SHA256SUMS` cover the deliverable bytes; manifest cannot hash itself, and the checksum file excludes itself. Original procedural geometry; no copied models, textures, logos, or third-party assets. Intended for project commercial redistribution.

## Blocked / lead review gates

No production-engine import, actual simulated collisions, mass/inertia, impulse tuning, dynamic stability, crowd flow, performance, seat/entry IK or animation, runtime door obstruction, save/load or creative acceptance performed. Simplified props have no deformation, cloth simulation, additional LODs or interactive subparts. Preview lighting is illustrative. The new ID/path and sidecar extensions are proposals only; do not adopt a shared format without lead approval. No changes to existing assets or contracts. No self-merge.
