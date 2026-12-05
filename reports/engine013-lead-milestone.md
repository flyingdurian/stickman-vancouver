# ENGINE-013 — Rainline Yard 06 major milestone

## Director feedback and independent baseline
Yard 05 creative review: crashes 3.5/10 (3 previously), bowling/chain 5.5/10 (5), combat 7/10 unchanged. Director wants substantial improvements per playtest, not incremental test loops: deep progressive wreckage with terminal loss of drive, shattered windows, collapsed and detached panels/doors; no floating/sliding while attacking, recognizable discoverable combinations, low and high heavy kick with launch, stronger injury consequences; explore a higher fidelity stylized humanoid without the production cost of photoreal/full new character rig. Keep previous builds immutable.

QA #74 at 31809b32f21a62c7a918c3da7baf604ecd59e3fa: 14 graphical sessions and 56 screenshots, all 27 manifest entries, 43/43 paired player contacts and 47 NPC hits, four focus-on grounded variants, measured mobility loss 36%, paddle actual +150ms recovery, both combos under targeted timing, five parries, guard break, bowl10/10. Vehicle inspection only partial, lower side/rear cropped despite rays; right lamp/severe sides and physical Windows/audio/soak not covered. No creative acceptance from telemetry.

Source inspection f2eb7fd9: drive retains 35% speed floor at zero car_hp; module region stages capped at S2; step_core multiplies held direction movement by .45 during active attack, causing sliding. Actual fix needs movement and collision geometry, not another tuning label. Existing 3D skeleton, GLB imports and authored pose/contact assets are reusable. New visual shell is a compatible prototype, not a new production rig or approved replacement.

## Assignments
- Lead ENGINE-013 #75, branch work/engine-013-rainline-06 (base bedb00ec0ac16f9664c50212f41921fddf3602e5). Own actual destruction/movement/animation integration, vehicle function/terminal wreck, camera HUD-safe bounds, performance, exact exports.
- ART-008 #76 deep vehicle modular wreck stages, doors/glass/wheel/crush meshes and manifest. First art priority.
- ART-009 #77 reusable stylized shell/variants, planted motion and high kick. Prototype with side-by-side existing model. Art can iterate with Gameplay directly through issues; no shared rig contract overwrite.
- GAMEPLAY-004 #78 deterministic v3 rules, movement phase/root/foot, discoverable combo and high kick.
- SIM-006 #79 bounded fair movement/spacing/commitment policies tied to same actions.
- AUDIO-006 #80 glass/metal/engine failure and weight-bearing/finisher layers, auditable source.
- QA-004 #33 prepare only; new independent candidate after integrated playable evidence. World #34 unchanged, no need to interrupt world feasibility.

Coordination: agree IDs, units and local adapter semantics in #75 before incompatible assumptions. Keep prior stable IDs and assets, version new assets; no shared contract change without lead review. Use metres, seconds in animation and ms in rules with explicit conversions; world +Y and local +Z; actual contact via existing sweep authority. No specialist engine edits. Pin exact delivered commit IDs and verify manifests, preserve prior regressions. Agent execution occurs when user relays assignments to the respective chats; no claim that agents have begun or completed based solely on issue creation.

## Major milestone acceptance (not creative numeric rating)
1. Same vehicle through multiple distinct front/side/rear impacts past prior visible ceiling; glass/panel/door break and detach, exposed severe crush; wheel/drive impairment; genuine terminal non-propulsive vehicle, coasts and collides, safe exit, reset restores. Weak wall, cargo and bowling maintained. Actual later contact still meaningful. No exaggerated full-softbody claim.
2. Matched ordinary input held-W and stationary attack movement: planted support and authored collision-constrained step, no constant sliding, readable impact and recovery. Both combo routes demonstrated in casual real combat without requiring parry, visible buffer/finish feedback, negative cases guard/whiff/interruption. Heavy high kick actual contact and distinct launch, low kick/grounded still work. Existing parry, Paddle, injuries, reward ledger preserved.
3. Actual stylized prototype rendered in engine and compatible animated asset, silhouette/rig/contact consistency and measured cost. Director approval required for final identity. No wholesale art replacement or photorealism.
4. Continuous normal-control footage and explicit matched comparisons, actual audio cue and listening caveats, inspect unobstructed full body within safe screen bounds. Software vs hardware FPS explicit. Independent QA exact candidate; private Windows editor-free ZIP and separate internal evidence. No public plaintext, no self-merge, no formal creative acceptance until director review. Avoid intermediate director playtest requests; use engineering/QA loops internally.

Current status: task definitions and branch established, no new Yard06 runtime/build yet. Waiting for actual specialist deliveries for new authored asset integration; lead can develop mechanical/controller foundation in parallel. Next lead action after delivery: read exact PRs and map, implement, verify and package one substantive milestone. No automatic background work or unsupported completion claims.
