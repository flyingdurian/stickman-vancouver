# QA-003 v0.1 — gate report
Decision: HOLD. Scope #21 / #17. 0.5A checkpoint reviewed at 4cf80ffa97d12261ece4b287b875bd78e9e76f0e (PR #15). QA-002 PR #13 remains complementary. This branch is based on main per AGENTS.md; no production changes or self-merge.

## Executed independent evidence
tests/qa003_checkpoint.cjs was evaluated in V8 against repository-fetched exact combat core/runtime, extracted base update/interaction and passive doll functions and 18-joint metadata. 13 probes, 10 pass, 3 fail. Manual 120 Hz update and 60 Hz doll stepping, deterministic fixture placement; stubbed world/audio/incident notifications, no real DOM or GLB render. Exact input blobs/results in reports/qa003-checkpoint.json. This is not the lead's browser test and does not replicate an entire game session.
- A01-A04: out-of-range, one hit for close contact (HP 81), wall miss and rear miss/no snap. Important limitation: A03's short distance wall fixture can overlap player collision radius; it proves the isolated obstruction branch but not a legal in-game placement. Candidate C02 requires collision-clear endpoints and no-wall positive control, or a separately labelled geometry fixture.
- A05-A06: directional pre-damage guard verified by actual resolver and HP handler with synthetic contact: 8 HP becomes 5, guard costs 10 stamina; rear guard receives full 19 damage.
- A07 P0 proposed: guard chip damage at HP 2 gives HP 0, alive=false, down=false. The guard early return bypasses normal zero-HP transition. Reproduce via direct actual resolver + hitResult in fixture; full-game softlock not established. Candidate C04 should test both player/NPC and subsequent recovery.
- A08: timed evade yields zero damage, action resolved flag rejects duplicate resolution. Not proof of spatial avoidance or full active-window contact correctness.
- V01 P0: 1/30 s simulated update, player car at z=0 speed 10 and stationary other at z=2.6. Player car reverses to -1.837388862 m/s and z=0, other remains stationary. Legacy player-only response. Candidate V01/V02/V07 require momentum transfer and separation, with external impulses accounted for.
- V02 P0: both exits obstructed, old interact() clears seat and places player at car centre. Reproduce in isolated fixture; candidate V06 requires safe refusal/alternative.
- V03: slow simulated entry at 1 m/s assigns player.car, changes owned true and speed zero. Existing instantaneous lab behavior; does not validate new door animation, occupied seats, abort or entry-state policy.
- R01/R02: 240 passive solver ticks each, no sampled blocked/floor penetration and all joints finite; max link deviation about 0.0223 m open and 0.0183 m near wall. No angular-limit acceptance threshold supplied. This does not establish active ragdoll, correct recovery, stress stability or visual feel.
- Trace checker self-test: 8/8 expected outcomes matched (positive, negative and blocked evidence). Synthetic input only; see reports/qa003-checker-selftest.json.

## 0.5A source review only
The 0.5A builder replaces legacy attack wrapper; live adapter uses same rig matrices for pose/contact, samples strike endpoints, checks boxes, pre-damage resolve and shared NPC state. Remaining limitations: timed dodge, movement locks, close reach and partial aim assist are design/tuning matters; passive doll solver has link constraints but no active muscular control; vehicle response and exit are legacy. Source uses placeholder tone, not verified audio files. No crowd-tier benchmark shown. Save/phone and full NPC/witness/traffic behavior not independently tested in this turn. Existing lead report is not independent QA evidence.

## 0.5B evidence status
| Gate | Status | Needed |
|---|---|---|
| C01-C06 combat | BLOCKED | exact integrated build, legal obstruction and moving-target contact traces, low-HP guard recovery |
| R01-R05 ragdolls/props | BLOCKED | actual joint/velocity/angle/penetration limits, bounded impulses, recovery and visual playback |
| V01-V07 vehicles | BLOCKED | pair momentum/torque/separation, tunneling and entry/abort/seat traces |
| D01-D06 crowds | BLOCKED | actual tier counts, stable identities, caps and repeated crowd stress traces |
| A01-A02 audio | BLOCKED | decoded real bank, actual playback, concurrency limits/mix and listening |
| S01-S02 save | BLOCKED | same-origin persistence across restart and before/after fields |
| U01 camera/controls | BLOCKED | live input and visible behavior |
| F01-F03 performance/free-play | BLOCKED | real foreground 10 minutes, GPU and CPU cadence, hardware and frame percentiles; 20-minute product extension separate |
| Creative feel | NOT RUN | actual playable comparison and director sign-off |

Container has Node and Chromium, but git ls-remote failed resolving github.com. No complete baseline checkout or generated 0.5A HTML available in the working container; tree contains source and binary GLBs, not generated build. No independent live browser screenshots, actual GPU/CPU renderer, audio, save, FPS, 10-minute session or crowd measurements. Do not confuse simulated seconds with elapsed real-time. Issue #17 did not contain an exact 0.5B candidate at start. When a candidate is posted, execute new independent run where tools permit.

## Lead handoff
1. Fix A07 and regression-test terminal HP path; ensure new car/seat response resolves V01/V02.
2. Supply exact candidate commit and reproducible build artifact with SHA256, control/simulation policy, read-only trace/export or equivalent fixtures, declared tolerances/caps and reference hardware. No runtime schema changes requested by this PR.
3. Run tests/qa003_physics_cases.md now available; use tests/qa003_trace.cjs as numerical evidence aid (not release oracle) and QA-002 browser collector on live game. Keep raw evidence. Distinguish actual fixture, live game and creative feel.
4. Retain HOLD until critical failures fixed and P0 gates executed; lead owns runtime, director owns creative acceptance.
