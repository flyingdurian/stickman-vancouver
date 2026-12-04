# ART-001 production delivery | contract 0.3

**Status:** delivered and offline-tested; not integrated, not creatively accepted. Lead owns review and integration. All six exact paths from `contracts/asset_requests.json` are included. Nothing in browser lab, shared contracts, or other role paths was modified.

## Handoff
Unzip into a clean working tree of `flyingdurian/stickman-vancouver` on a dedicated `work/ART-001-production-art` branch, inspect for conflicting existing files before copying. Proposed PR title: `[ART-001] deliver shared rig and Vancouver landmark kit`. Target `main`; request lead review; do not self-merge. Direct network Git access in the generation environment failed DNS resolution, and the connected GitHub tool accepts binary bytes only as textual base64, with no local file transfer bridge. No branch or PR was created. ZIP fallback is authorized by the handoff and AGENTS.md.

## Files
- `assets/art/characters/stickman_base.glb` + `stickman_base.rig.json` — shared 18-joint rig, one-joint weights, 17 physical-joint collider mappings, metre scale.
- `assets/art/characters/variants.json` — six compatible civilian presets, accessory IDs and bone-local primitive catalog; adapter not integrated.
- `assets/art/world/{canada_place,harbour_centre,steam_clock,street_kit}.glb` + corresponding `.colliders.json` — world models, metadata, clock steam and kit door sockets.
- Each requested file has a `.delivery.json` with SHA256, ID, version, status, provenance and limitations. `manifest.json` indexes all package files except itself, and `SHA256SUMS` lists the same files except itself and the manifest. ZIP SHA256 is external.
- `validation.json` — actual independent trimesh reimports and binary/numerical validation. 74/74 checks passed. `characters_contact.png` and `world_contact.png` are software renders from the imported meshes; variant accessories are previewed from primitive descriptions. `style_sheet.md` documents the common visual vocabulary. `proposed_contract_changes.md` isolates lead decisions; no changes applied.
- `source/` contains the original generation, validation, and preview scripts. To regenerate, copy the source directory outside the repo; run `python build.py`, then `python validate.py`, then `python preview.py`; generated files are placed in `source/delivery/`. To validate the packaged files directly, run `python assets/art/_delivery/ART-001/source/validate.py .` from the extracted repo root (regenerates validation.json). Dependencies Python 3, NumPy, trimesh 4.11.1, Pillow; preview script uses DejaVu Sans installed locally. No font files included.

## Source of truth read from main
- `AGENTS.md` blob `c76890fc018700eb892233467ba62dc6efab0c36`
- `docs/PRODUCT.md` blob `1e43d61b36f7a7f21279aaecf8c79f78b1f8c6fa`
- `contracts/interfaces.md` blob `7a823acc2e0ee3a3bff3e0124a8131d19d927447`
- `contracts/asset_requests.json` blob `108adf4a904d3a16686bb647a3ee511d59e17534`

## Unresolved gates
Godot/production engine not installed in this environment: no engine import, physics/ragdoll, collision response, door interaction, clock steam effect, animation, crowd performance or integration run. No Khronos validator installed. Variant runtime adapter and accessory creation are pending. No creative approval is inferred. Landmark dimensions are artistic approximations; no survey reconstruction. Street kit is not a city map. Lead should verify import compatibility, then creative director reviews rendered in-engine results. No third-party models/textures were used.
