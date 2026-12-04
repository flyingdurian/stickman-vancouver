# ART-005 | Authored character motion, v0.3

Issue #47 / ENGINE-008 #46; design context #28, previous native checkpoint #44/#45, corrective draft PR #48. The creative director rejected 0.6B combat feel; this delivery targets animation, not vehicle handling or new content. Status: delivered and offline-tested, pending Lead Developer adapter approval, Godot import/playtest and creative acceptance.

## Runtime-ready data candidates

- `assets/art/characters/motion/ART-005_motion.json`: authoritative engine-neutral local joint samples and markers. Proposed ID ART-005A. 262 poses across eight clips, nominal 30 Hz plus exact marker samples. Time in seconds, dimensions in metres, +Y up/+Z forward. `p` is the absolute local pelvis translation; `q` contains 18 absolute local xyzw quaternions in the listed source joint order. All other local translations and all local scales remain the source rest values. Linear pelvis interpolation; normalized shortest-arc quaternion slerp. Root remains fixed: external movement/physics owns world translation and yaw. No engine-specific pose-offset convention is assumed.
- `assets/art/characters/motion/ART-005_animated_reference.glb`: proposed ID ART-005B. Standard glTF animation channels on the exact ART-001 source scene, skin and geometry, duplicated only to provide a directly inspectable animated reference. Eight named animations, each with 18 rotation tracks and one pelvis translation track. Import the animations onto the existing actor; do not spawn a second character or replace the canonical rig. GLB extras include markers and intended looping; importer support for extras is not guaranteed; JSON is authoritative.

Source ART-001A SHA256 `1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31` from PR #4, also verified by ENGINE-008. Exact rig, 18 joints, identity rest rotations, same skin/mesh/materials/inverse bind matrices. Source asset itself is not modified. Source provenance: ART-001 original procedural geometry; all motion targets and bake are original authored for this project, no external motion capture or clips. Intended project commercial redistribution.

## Clip sheet

| Clip | Duration (s) | Loop | Design intent |
|---|---:|---|---|
| ready_guard | 1.600 | yes | Offset feet, hands ready, gentle weight transfer |
| ready_loose | 1.800 | yes | Low open hands, asymmetric relaxed stance |
| walk | 0.900 | yes | Alternating planted feet, torso counter-swing, 1.35 m/s reference |
| run | 0.640 | yes | Lower, forward lean, stronger knee lift, flight intervals, 3.10 m/s reference |
| light_swing | 0.385 | no | Short horizontal snap, immediate counter-rotation, compact return |
| heavy_swing | 0.620 | no | Raised backswing, load/release, broad downward cross-body arc and longer return |
| stagger | 0.560 | no | Rapid recoil, catch step, return to guard |
| get_up_back | 1.140 | no | Canonical back-down to seated brace pose, crouch, rise and guard |

Light: windup ends 0.085, proposed active contact 0.120–0.205, nominated contact 0.145, recovery starts 0.225. Heavy: windup ends 0.160, proposed active contact 0.220–0.310, nominated contact 0.250, follow-through/recovery boundary 0.340. Overall clip lengths match the 0.6C baseline at neutral attack-rate multiplier, but the active windows are deliberately narrower to follow the visible forward stroke. Markers are animation hints, never a damage rule. Each swing includes sampled hand_R and nominal tip trajectories computed from the local +Z offset of 0.27 m; this is a reference, not the actual equipped tool mesh or hit volume. The existing 0.6C facing-based tip approximation does not follow the animated wrist; lead must align queries with actual equipped-tool transform, sweep between physics samples, and preserve obstruction, guard, one-contact/strike and miss behavior. Scale pose time and markers together if attack rate changes. No combat rules or timing code included.

Walk/run are in-place loops. At the reference speed the planted foot moves backward in root coordinates to cancel external forward travel. Drive clip playback from actual planar speed and blend gait transitions; arbitrary speed or terrain without foot IK can introduce slip. No root motion or engine logic. Ready, strike and reaction exits match guard first pose; blend from current pose rather than snapping. Stagger assumes a frontal reaction; adapt orientation in the engine. Back-down recovery is one canonical floor alignment and an authored rise, not active balance, a verified hand-support simulation, or a general ragdoll solver. Select only after checking physics pose, floor/obstacles and alignment; blend from the live fall, preserve world position/HP/aggro, never teleport into this clip. Prone/side recovery not supplied. Terminal characters must not rise.

## Verification

`validation.json`: 277/277 offline checks. Exact source SHA, preserved scene/skin/source buffers, independent trimesh geometry reimport, animation channel/accessor parity, normalized quaternions and sign continuity, exact loop pose seams and guard exits, 120 Hz-plus-markers interpolation/FK on real rigid-skinned vertices, unchanged limb lengths, reference foot planting, floor clearance, rotation step threshold, forward-active windows and separate light/heavy tip arcs. Max bone length numerical error 3.34e-16 m; maximum interpolated floor penetration about 6.3 mm; max stationary ankle drift under 4.6 mm; walk/run reference stride Z error under 0.9 mm. Heavy tip travels 5.45 m vs 2.57 m light over the full cycle, not attack reach or physical force. Actual forward peak at nominated contact ~0.95 m for each. Largest single-key local rotation step ~63.35 degrees in stagger, rapid intentional recoil; no claim of perfect anatomical joint limits.

`contact.jpg` is rendered from final source rigid skin and actual sampled transforms; orange line/dot denotes nominal hand-local tip reference, not a gear mesh. Reproducible scripts `build.py`, `validate.py`, `preview.py` use Python 3 + numpy/scipy/trimesh/Pillow. Run from any directory with args `<exact source GLB path> <delivery root>`; scripts create/read exact output paths. Offline checks do not establish Godot import, on-screen gameplay feel, collision correctness, pose clipping with equipment or under physics, performance, or creative acceptance. Those remain lead/QA gates. Proposed IDs/adapter are additive; no shared contract, engine, existing art or other role files edited. No self-merge.
