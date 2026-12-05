# ENGINE-004 — Waterfront integration prototype

Status: integrated art; CPU renderer smoke-tested; GPU and persistent storage pending independent validation. Creative sign-off pending.

- Imports original ART-001 GLB mesh geometry, material colors and 18-joint skeleton. Three landmark meshes and street kit modules; compressed artistic geography, no surveyed reconstruction. Variant material tints only: six authored accessory presets are not yet fully mapped.
- WebGL 2 depth-buffer implementation and tested CPU software depth-buffer fallback.
- Jumping, timed melee, stamina, guard, existing dodge, NPC constrained passive ragdoll and vehicle knockdowns. Full active ragdoll, limb-specific hit detection, stable recoveries, interiors, navigation and audio integration are outstanding.
- Chromium 144 in restricted container: CPU depth-buffer mode, 50,730 static vertices; walk position changed from z=-56 to z=-59.14; jump height sampled 0.63 m; seeded close NPC attack yielded down=true and one ragdoll; phone opened; no observed JS errors. WebGL context unavailable. `localStorage` blocked for injected page. No production FPS, GPU, native-engine, or audio quality claim.
- Audio remains Lab 0.3 placeholders. AUDIO-001 branch stages generator and evidence, not WAV masters or runtime manifests.

Build: Python 3 + NumPy and SciPy, then `python tools/build_waterfront_04.py`. Uses source from Lab 0.3 and checked-in ART-001 models. Output `builds/stickman_waterfront_04.html` is self-contained. Open in Chrome or Edge. No external network required.

Next gate: verify GPU and save/load, integrate original sound bank, strengthen locomotion and contact physics, test a playable storefront interior, improve the Waterfront–Gastown streetscape, and implement original variant accessories.
