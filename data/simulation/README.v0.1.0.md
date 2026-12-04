# SIM-001A/B and SIM-002 delivery v0.1.0

Issue #9; supports milestone #8. Reviewed ENGINE-004 at a7550506272e7e741097cbbc7035e418fdd14596. PR base main per AGENTS.md. No runtime or shared contract changes.

- personality_profiles.json: 12 deterministic NPC profiles, two daily schedules, memory model and 4 schedule/seed vectors.
- event_scenarios.json: 11 isolated event-envelope scenarios, evidence-limited dispatch, contradictory reports, rain/collision City Pulse modifiers and replay.
- sim002_profiles.v0.1.0.json and sim002_scenarios.v0.1.0.json: utility weights and 20 decision vectors. Numeric tuning is a proposal, not a creative acceptance or measured gameplay target.
- validate.v0.1.0.cjs: standalone reference evaluator. Run from repo root: `node data/simulation/validate.v0.1.0.cjs`. No dependency installs. It checks checksums and isolated cases, not live engine behavior.

## Integration handoff

Resolve profile IDs at spawn; map schedule zone tokens to lead-owned navigation; use a per-NPC seeded decision stream, never wall clock. Supply perception from actual FOV/occlusion/range, retain personal event memory only, and queue intents through ENGINE-005's shared player/NPC action state machine. Guard/dodge here are intentions, not contact-side verdicts. Engine owns stamina spend, action locks, motion, collision, damage, safe recovery, save migration, actual police behavior and news UI. No attack timing or geometry is asserted. Replay/expiry tests are isolated per incident; multi-incident aggregation, sustained traffic/nav, witness memory eviction and save roundtrip remain integration tasks. City Pulse reports confirmed events only; underlying events affect traffic/caution, not publications. No missions.

Original synthetic fictional data and reference tests authored for this repository; no external assets or real personal information; intended for project use and commercial redistribution, repository owner to confirm final license. Delivered/reference-tested, not integrated or creatively accepted.
