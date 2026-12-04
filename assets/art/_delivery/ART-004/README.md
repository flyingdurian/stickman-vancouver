# ART-004 — Generation II Physics Toybox art

**Delivery status:** original assets delivered and offline tested; not integrated or creatively accepted. Issue #30, approved direction #28 and runtime scope #29. Contract v0.3; new art-only paths and provisional IDs. ART-001/002/003 remain unchanged. No new world schema, gameplay code or rig. The Lead Developer owns runtime integration and acceptance.

## Art kit

- `assets/art/world/destruction/toy_wall_{intact,fragments}.glb`: 3 m × 2 m fictional decorative wall, eight pre-authored convex toy chunks with center-local pivots and hull vertices. The intact scene and assembled fragment scene have the same world-space triangle multiset. Color seams are deliberately stylized. This is not a building structural model.
- `assets/art/world/destruction/toy_window_{intact,fragments}.glb`: 1.5 m × 1.54 m fictional decorative window, four pre-authored opaque glass toy pieces; four retained frame nodes. Each piece is independently detachable and has a convex proxy.
- `assets/art/vehicles/damage/front_bumper_fixture.glb`: one replacement mesh with nominal sedan dimensions; exact source node name `front_bumper`, per-vehicle mount translation and width scaling in sidecar. Intact = original mesh visible; damaged = replace it with fixture; fractured = detach fixture preserving world transform; reset = restore original. Do not duplicate original and replacement meshes. Existing chassis collision remains coarse and unchanged. No deformation or physics trigger specified.
- `assets/art/characters/expressions/{neutral,happy,angry,surprised,worried,dazed}.glb`: six separate head-local overlays with named eye/brow/mouth parts and an opaque curved cover, matched to the existing head material. Attach one at `head` with identity local transform and inherit uniform scale. Apply the existing character's `face` color override to `face_cover` exactly as to its head. Swap only one expression instance at a time. No new joints or facial morphs, blink, speech animation, combat timing, or face collider.
- `assets/art/characters/equipment/{ridge_helmet,harbour_guard,pulse_cuff_L}.glb`: head, chest and left forearm items with explicit named bone attachments. Proposed slots only. No stats, rarity, loot tables, armor collision or balance assignments. Do not stack with competing accessories before clipping review.

The wall/window sidecars specify intact/fragment paths, all named pivots, per-piece local bounds, hulls, frame boxes and visual state/reset pairing. Use only the appropriate intact or fragment scene; never instantiate both as visible/collidable simultaneously. A damaged pose may hide or detach one named piece. No real-world structural engineering, destruction force calculations, support logic, damage threshold, impulses, joint constraints, debris pool or sleep policy is provided. Those are lead-owned fictional gameplay decisions.

## World coordination

Facade category proposals for WORLD-001: generic fictional low-rise masonry infill and generic fictional window insert. These are reusable decorative modules, not a surveyed building, street layout, building footprint, or city-level pipeline. The World Engineer can classify compatible exterior categories; Lead approves placement, registry and integration. Do not infer real structural behavior from art geometry.

## Dependencies and reproducibility

Verified source ART-001 rig PR #4 (`74e5200beb6c5e73ab0badddc733eefb21b7fdf1`), ART-002 fleet PR #16 (`2b6cee4da1f1ebefa9fecd57d52901e5fc66eb09`), exact SHA256 values in manifest and sidecars. Existing assets are not re-delivered. Use prior delivered ZIPs as build/test inputs or archives of those exact art files. Python 3, NumPy, trimesh, SciPy and matplotlib. From repository root with a clean output directory, run:

```sh
python assets/art/_delivery/ART-004/build.py --output /path/to/output --art001 /path/to/ART-001.zip --art002 /path/to/ART-002.zip
python assets/art/_delivery/ART-004/validate.py --output /path/to/output --art001 /path/to/ART-001.zip --art002 /path/to/ART-002.zip
python assets/art/_delivery/ART-004/preview.py --output /path/to/output --art001 /path/to/ART-001.zip --art002 /path/to/ART-002.zip
```

The `validation.json` report contains 954 passing checks (raw GLB structure, independent scene import, geometry and transforms, exact intact assembly, convex bounds, source eyes clearance, matching source skin material, named bone attachment and bumper fit). The contact sheet is a software render from imported geometry, including the original rest rig and fleet; exploded poses are presentation offsets, not runtime physics captures. `SHA256SUMS` covers all delivered files except itself. `manifest.json` indexes individual sidecars and their asset checksums. Verify `sha256sum -c assets/art/_delivery/ART-004/SHA256SUMS` from repo root.

## Open gates and limits

No Godot import/native/browser export, real-time debris, body collision, seated/posed clipping, animation, vehicle damage, crowd performance or creative acceptance demonstrated. Single LOD0, stylized opaque window, simplified per-piece convex hulls, no fracture simulation. Face overlays use a curved skin-colored cover (potential edge/shading or variant color issues); original eyes retained underneath. Helmet/raised eyebrow clipping, existing hats, posed cuff/torso/arm conflicts require runtime test. Gear is visual only. Bumper nonuniform scale must be baked into detached collider; chassis proxy remains unchanged. All IDs, state labels, slots and metadata are proposed, not a new shared contract. No actual playable build is claimed.
