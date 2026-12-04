# QA-002 v0.1 — independent gate report

**Decision: HOLD / not evaluated for release.** No candidate 0.5 playable build was tested. This is an independent QA delivery, not creative approval.
Baseline: ENGINE-004 branch pinned to a7550506272e7e741097cbbc7035e418fdd14596. QA branch based on main per AGENTS.md, rather than including unrelated unmerged engine code. Issues #8 and #10 remain open.

## Executed evidence
The original definitions were fetched by GitHub blob from the pinned sources and evaluated in a controlled V8 JS sandbox. The baseline runner extracts exact single-line definitions and executes them in a deterministic stubbed environment. The windup is manually advanced rather than the full update loop. 9/9 expected baseline observations matched (7 defect/limitation reproductions, 2 controls). This is not an integrated playthrough, proof of frequency, or proof of animation/audio quality. See reports/qa002-baseline.json for observed values and source blob SHAs, tests/qa002_baseline.cjs for executable fixture and command.

- B01 P0: through-wall punch, endpoints clear, target HP 100 -> 76.
- B02 high: rear target receives 24 damage and player yaw snaps pi radians. This characterizes auto-facing; assess any documented target assistance separately.
- B03 control: 3 m away, HP stays 100.
- B04 high: rear-facing guard HP 100 -> 98.2, stamina 100 -> 94; source mutates HP before refund.
- B05 P0: guarded hit at HP 8 resets HP to 100 and moves player to (3,10), without guard stamina cost. Low-HP guard decision is bypassed by lethal recovery.
- B06 high: active dodge timer alone prevents damage from rear NPC at 1 m even with no spatial displacement in fixture. Invulnerability frames may be a legitimate future design choice; test against actual documented contact-side/dodge rules, not an assumed prohibition on all i-frames.
- B07 high: both lateral exit points obstructed, exit falls back to vehicle centre. Fixture has simple axis-aligned walls, not a rendered vehicle.
- B08 high/pending design disposition: in-memory storage stub saves cash but load sets wanted=0 and empties police. This demonstrates missing persistence fields; not proof that actual browser storage works. Lead must document any intentional transient resets.
- B09 control: camera boom ray fraction contracts when wall intersects. No evidence of visual stability during orbit.

## Source review only (not additional executed tests)
0.4 calls oldStrike after windup; nearest-radius target selection and heading snap have no limb-sweep or line-of-sight checks. NPC retaliation applies HP loss in tickPerson without windup; guard wrapper post-processes damage. Constrained passive ragdoll exists but recovery/penetration and active physics not validated. Phone toggles UI; movement update is not clearly gated by phone state. Engine reports WebGL2 or CPU fallback; lead's own ENGINE-004 note reports restricted Chromium 144 software mode and save blocked for injected page. Audio tone uses oscillator; actual sound files are not established for 0.4. None of these source observations substitute for an independent integrated run.

## Integrated test status (0.4 baseline and 0.5 candidate)
| Area | Waterfront 0.4 | Waterfront 0.5 | Evidence needed |
|---|---|---|---|
| C01-C10 combat/NPC/falls | Isolated B01-B06 only; full runtime BLOCKED | BLOCKED | Posed contact trace, HP/actions, actual controls, multiple seeds |
| V01-V03 vehicles/doors | B07 isolated exit only; full runtime BLOCKED | BLOCKED | Drive, collisions, exits, interiors |
| M01-M02 movement/camera | B09 ray math only; full runtime BLOCKED | BLOCKED | Screen/video, movement/camera samples |
| N01 witness/news | NOT RUN | BLOCKED | Perception traces and incident logs |
| P01 phone | Source review only; full runtime BLOCKED | BLOCKED | Manual UI/input exercise |
| S01-S02 save | B08 storage stub only; actual storage BLOCKED | BLOCKED | Normal-origin persistent profile, cross-restart compare |
| A01-A02 audio | Placeholder source; listening BLOCKED | BLOCKED | Actual sound bank, event playback and listening/mix evidence |
| G01 city/art | NOT RUN | BLOCKED | Comparable screenshots and actual gameplay |
| F01-F03 free-play/perf | BLOCKED | BLOCKED | Actual interactive 10-min and 20-min logs, hardware and renderer |

## Environment and limitations
Execution container git ls-remote failed: Could not resolve host: github.com. GitHub connector can read text/commit files but not retrieve binary GLBs into the execution container. Baseline branch contains build inputs, not generated Waterfront 0.4 HTML. Chromium executable and Playwright are present, but this does not make the game runnable without the complete build. Actual platform/renderer/FPS/frame times for gameplay are UNKNOWN, not zero. No independent game screenshots, video, audio recordings or full-play metrics exist. The browser collector's metric helper was separately copied into Python and checked with empty/four-sample cases; full collector was not executed on a game. Its candidate renderer discovery is best effort and does not assume a shared debug contract.

## Lead handoff
1. Provide reproducible integrated 0.5 HTML or playable executable with exact commit/build hash and normal-origin hosting; supply control list and documented contact/guard/dodge/recovery/save semantics.
2. Make approved read-only debug telemetry or equivalent reproducible fixture available for contact/action IDs, damage decisions, rig transforms, collisions, and NPC decisions; no QA change to runtime contract requested in this PR.
3. Run tests/acceptance_cases.md on hardware WebGL2 and software fallback, then log case outcomes and measured cadence with tests/qa002_browser.py. Use --commit and --hardware; use same --profile and --port for save/relaunch, a new output directory per session. Keep private browser profiles and personal data out of git.
4. Send creative director actual build and recorded visual/audio findings. P0 failure or blocked check holds QA release recommendation; lead owns fixes and integration, creative director owns final sign-off.

Status: test assets delivered; isolated baseline tested; integrated candidate untested; no self-merge. No production source, dependencies or contracts modified.
