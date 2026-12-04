# QA-003 v0.1 — ENGINE-005B physics playground regression protocol
Refs #21/#17, #8; extends QA-002 PR #13 (not a replacement). Original QA material, no runtime contract changes. Checkpoint 0.5A is distinct from 0.5B candidate. No candidate posted in #17 at preparation time.

## Execution and evidence
- Pin candidate commit, build command, executable/HTML SHA256, OS/browser/CPU/GPU/RAM/driver, viewport/DPR, actual renderer (GPU or CPU), control mapping, seed, physics timestep and approved tuning limits. Record origin and save profile. Capture the documented mass/impulse/penetration/joint limits, maximum ragdolls/voices/actors and entry speed policy before testing; missing limits block corresponding quantitative gates. No new limits are imposed by QA.
- For fixtures, use lead-approved setup/debug tooling or ordinary gameplay, no engine edits. Use at least 3 seeds, 10 repetitions of contact/boundary cases and both mirrored directions; reset between runs. Record tick/time, initial and final state, input, contacts, actor IDs and any exclusions. At least 120 simulation ticks after every impulse and until recovery; 10 s after dense simultaneous contacts. Record a replayable input log when available. Real-time runs separate from manual fixed stepping.
- Tests/qa003_trace.cjs is an offline QA evidence checker. It accepts manually exported or adapted debug snapshots in its documented QA-only format; it does not hook runtime or substitute reference physics for actual engine. Its self-test validates the checker only. Missing telemetry = BLOCKED, not a pass. Capture visible motion, audio and creative experience separately.
- Use QA-002 browser capture tool once available on integrated branch: tests/qa002_browser.py (or checked-out PR #13). Manual input route, normal localhost origin, persistent profile. Report rAF cadence separately from simulation tick and GPU profiling. All case results must link actual artifacts, not only summary labels.
- Severity P0 for stability/contact/seat/audio/persistence and ten-minute session failures. P1 for scaling to provisional target, expressive visual polish and 20-minute extension. No release recommendation with P0 FAIL/BLOCKED or missing creative sign-off. Lead determines thresholds and P1 disposition. Record documented intentional deviations.

## Combat / physical response (P0)
| ID | Setup and steps | Expected + evidence |
|---|---|---|
| C01 | Empty plaza, standing target, no aim assist behind/lateral; compare ten punches/kicks/pushes beyond maximum swept reach, just inside reachable range, and during windup/recovery. | Only valid visible contact in active interval; no damage/impulse/event from misses; pose, target collider, action ID, HP/velocity/tick trace. |
| C02 | Place a thin static wall between fully collision-clear attacker and target, verify both endpoints and positive control reach without wall; if game reach cannot accommodate both, use approved isolated contact fixture and mark live test blocked. Repeat at corners and varying timestep. | No damage/impulse through solid; contact returns obstructed/miss; no snap around wall. |
| C03 | Hold overlapping contact across active ticks and multiple body parts; cancel during windup/active; repeat after recovery. | At most one result per action/target; canceled strike cannot hit; legal next action works. Record action IDs and dedupe. |
| C04 | Guard facing front/rear/side; early/late and exhausted guard, HP 8 and 2; include guard chip damage at exact lethal boundary for player and NPC. | Guard decision precedes damage; correct facing/stamina; zero HP must transition to documented recovery/death state, not inert alive=false without recovery. No resurrection teleport; hold controls and verify later recovery. |
| C05 | Dodge immediately before/during/after contact and with blocked sidestep; compare across seed and timestep. | Consistent documented timed and spatial dodge policy, not an accidental immunity bypass; contact trace plus visible reaction. |
| C06 | Deliver same allowed input to small/large character fixtures in open area, wall/corner and next to prop. | Distinct readable non-graphic response, bounded impulse, mass-aware response per tuning, no numerical explosion. Record velocities, masses, impulses and contact locations; subjective feel separate. |

## Ragdolls and props (P0)
| ID | Setup and steps | Expected + evidence |
|---|---|---|
| R01 | Trigger mild/strong contact, head-on/side/rear, floor/curb/wall, near prop; three heights and body sizes if supported. Sample all 18 joints at each fixed tick, 4 s minimum. | Finite positions/velocities, joint angles within declared limits, link error and penetration below approved tolerance; floor contact settles without endless jitter. |
| R02 | Apply repeated impacts while down, then stop inputs; trigger during get-up; repeat 10 times per seed. | No duplicate ragdoll ownership or infinite activation; coherent impulse transfer, clean recovery or valid retry, no root teleport into solid or stuck zero HP. |
| R03 | Force blocked recovery on all nearby locations; remove obstruction later. | Recovery defers safely; no teleport into geometry, no permanent stuck state after clear location available. Track world root and collider each tick. |
| R04 | Compare passive falling body against active bracing/get-up when advertised. | Video and torque/constraint state demonstrate actual active control if claimed; passive-only implementation explicitly labelled. |
| R05 | Collide a movable prop with car/character and then a static wall. Repeat same impulse for unequal masses. | Movable bodies respond within caps; static world pose unchanged; no NaN, persistent overlap or uncontrolled momentum increase. |

## Vehicle physics and fictional interaction (P0)
| ID | Setup and steps | Expected + evidence |
|---|---|---|
| V01 | Controlled two-car fixture with no throttle/brake during measured impulse; matched masses, one stationary, head-on and rear approach. Repeat with unequal masses. | Both vehicles change momentum; contact impulse vectors equal and opposite within approved tolerance in isolated pair; account for external impulses or mark momentum check blocked. No demand for kinetic-energy conservation in dissipative/cartoon physics. |
| V02 | Glancing impact left/right with offset contact, then three-car contact. | Both movable bodies respond; yaw direction consistent with torque and tuning, bounded rotation and velocity, separation within declared settling window. Record pre/post position/velocity/yaw, masses, contact normals, external impulses. |
| V03 | Start overlapped, then collide at maximum permitted simulated speed against thin static barrier and vehicle; repeat 30/60/120 Hz render cadences, fixed physics rate logged, and induced frame stall. | No tunnel/NaN; penetration resolves to tolerance; static barrier remains fixed. Observe each physics substep, not just final frame. |
| V04 | Approach parked, occupied, slow-moving simulated car; use contextual input once and hold/spam input; speed just below/at/above documented threshold. | Only allowed entries succeed, visible door/seat transition, unique seat owner, no real-world procedural detail. Trace state transitions and actor/vehicle IDs. |
| V05 | During entry attempt change permitted speed, block door, cancel, or trigger impact; repeat from both sides. | Abort cleans locks, seats and ownership; no duplicate occupant, unintended transfer or orphan interaction. Reattempt succeeds when conditions clear. |
| V06 | Exit stopped or above permitted speed; one side obstructed then both obstructed; repeat near wall/other vehicle. | Safe exit or stay seated; no chassis/solid overlap, no premature ownership transfer. |
| V07 | NPC traffic collides with NPC traffic, player car, prop and static building; repeat in dense scene. | No player-only collision asymmetry, no runaway speed, stuck overlaps or teleport; account for traffic steering/control forces. |

## Crowd and budgets
| ID | Setup and steps | Expected + evidence |
|---|---|---|
| D01 P1 | Empty street and configured tiers of 20 persistent, 55 reactive, 175 ambient (250 provisional total); also run 20 and 75, then highest approved count. Hold 60 s each, same camera route/seed. | Report actual unique live counts by tier, actor IDs and frame/tick time distributions. 250 is benchmark, not an unconditional pass requirement. No silent despawn to inflate performance. |
| D02 P0 | Fictional festival/parade stress scene: walk/orbit through dense crowd; trigger non-graphic local physics contacts using allowed sandbox inputs. Repeat at each tier. | Local contacts visible, distant agents simplified; no unbounded spawn, duplicated IDs, NaNs or permanent jams; cap maintained per tick; record live/peak counts, physics-active and ragdoll counts. |
| D03 P0 | Traverse tier boundaries repeatedly, return to persistent NPCs; change memory/relationship/position then downgrade and promote. | Persistent identity and consequential state preserved; documented ambient replacement allowed; no duplicate live IDs or orphan ragdolls. |
| D04 P0 | Exhaust declared ragdoll budget using controlled stress fixture, then trigger additional contact and later recover actors. | Cap never exceeded; documented fallback behavior, no invisible physics bodies or starvation after recovery; repeated runs release slots. |
| D05 P0 | Sustained crowded scene 10 min, move camera, change weather, vehicle/prop interaction and contact effects; record every tick or bounded sample with explicit gaps. | Stable entity, ragdoll and audio allocations; no unbounded growth, CPU fallback measured separately; any telemetry gaps block assertions over missing intervals. |
| D06 P1 | Same event with and without witnesses and different persistent profiles; compare near/ambient behaviors. | Distinct required reactions without omniscient law; not every ambient actor requires full personality. Record observations and IDs. |

## Integrated playback, persistence, usability, performance
| ID | Setup and steps | Expected + evidence |
|---|---|---|
| A01 P0 | Confirm real AUDIO-001/002/003 bank paths/hash and decoded buffers; trigger impact, fall, vehicle contact/door, crowd, footstep/weather and UI. | Actual file playback (not merely manifest or oscillator), event timing, cue variation, active source counts and mix peak, listening notes. |
| A02 P0 | Stress repeated impacts with ambience/engine/UI at declared voice cap and near/far sources; mute/unmute; headphone and speaker audition. | Bounded concurrency, priority/stealing policy respected, no unbounded source leaks or obvious clipping; actual output measured where possible, creative listening separate. |
| S01 P0 | Save persistent NPC IDs/state, ownership/seat state policy, cash, HP, weather/time/news and player position; change; load; close browser and relaunch same origin/profile. | Consequential fields match declared save policy; transient physics resets documented, no ghost seat or resurrected duplicate; before/after comparison. |
| S02 P1 | Save/load while down, in entry transition and near crowded tier boundary; corrupted save in isolated profile. | Valid restore or safe refusal; no corrupted latest good save, no invalid actor state. |
| U01 P0 | WASD/jump/attack/guard/dodge/vehicle/phone in close wall and crowded scenes; blur/release; orbit, change viewpoint. | Usable camera, no clipped or locked control after transition; simple inputs; no forced mission. |
| F01 P0 | 10 minutes foreground: 0–2 walk/camera and crowd; 2–4 non-graphic combat and recovery; 4–6 drive/collision/entry/exit; 6–8 crowd/props/phone/audio; 8–10 save/load and return waterfront. | No crash, unhandled exception, softlock, irrecoverable state or critical defect. Actual human input required; capture timestamps, route, screen/video and console. |
| F02 P0 | Same fixed-seed route at 20/75/250 or approved maximum, GPU and CPU fallback separately, 10 s warmup; 1280x800 and normal desktop resolution. | Actual counts, mean FPS, p50/p95/p99/max frame ms, >33.3 ms counts, simulation step time/overruns if exposed, hardware/driver, renderer and visibility. Lead approves reference budget; no invented FPS gate. |
| F03 P1 | Extend F01 to 20 min under PRODUCT v3.0. | No crashes or corrupt saves; track separate from 10-min milestone. |

## Independent creative review (not an automated pass)
Assess responsiveness after actual input, readable contact, variety and weight of reactions, expressive cartoon tumbling, coherent vehicle yaw and crowd activity, audio mix quality. Compare 0.5A/0.5B at same viewpoints; record specific examples with clips. Creative Director approves feel; QA reports observations and retains technical HOLD until P0 evidence supports change.

## Commands
- Checkpoint: `node tests/qa003_checkpoint.cjs /path/to/05a-checkout` (nonzero expected while known failures persist; not compatible with arbitrary redesigned engine).
- Trace checker: `node tests/qa003_trace.cjs --self-test`; `node tests/qa003_trace.cjs actual-candidate-trace.json`. See tests/qa003_trace_format.md. Do not use synthetic self-test input as candidate evidence.
- Candidate acceptance: populate reports/qa003-gate.md case results in a new versioned evidence report, attaching actual traces and media. All 0.5B cases are BLOCKED pending exact build and telemetry; no creative approval.
