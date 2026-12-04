# AUDIO-002 proposed cue map (interface v0.3)
All paths below are relative to `assets/audio/runtime/v0.3/`; filename ranges are inclusive, zero-padded (e.g. `01–03` means exactly 01, 02, 03). `manifest.json` enumerates each exact path, SHA, frames, channels, source provenance and nominal gain/distance. These are local cue labels, NOT new world-event IDs; engine event wiring and final mixer remain lead-owned. Existing world-event names are cited where applicable. No new masters created; guards and collisions are clearly marked temporary proxies. Trigger only on confirmed simulation state transitions, never every update tick.

| Cue / trigger | Exact relative files | Gain dB / distance m | Selection and concurrency |
|---|---|---|---|
| Rain weather intensity (`weather.changed`, then continuous weather state) | rain_city/rain_light.opus; rain_city/rain_steady.opus | -7 each / stereo nonspatial | Equal-power blend; silence at zero; 1 each, smooth 1 s |
| Harbour shoreline zone | rain_city/harbour_waterfront.opus | -8 / stereo nonspatial | 1, fade zone 1 s |
| Distant traffic zone | rain_city/distant_light_traffic.opus | -8 / stereo nonspatial | 1, fade zone 1 s |
| Transit zone | vancouver/transit_rumble.opus | -8 / stereo nonspatial | 1 |
| Industrial harbour zone | vancouver/harbour_industrial.opus | -10 / stereo nonspatial | 1; blend with waterfront, not full level simultaneously |
| Crossing zone | vancouver/crossing_ambience.opus | -8 / stereo nonspatial | 1 |
| Dry asphalt foot contact | footsteps/dry_asphalt_01.wav–04.wav | -6 / 1–18 | No immediate repeat, 1 per foot contact; max 12 nearby steps |
| Wet asphalt foot contact | footsteps/wet_asphalt_01.wav–04.wav | -6 / 1–18 | same; use actual surface/wetness |
| Concrete foot contact | footsteps/concrete_01.wav–04.wav | -6 / 1–18 | same |
| Grass foot contact | footsteps/grass_01.wav–04.wav | -6 / 1–18 | same |
| Interior foot contact | footsteps/interior_01.wav–04.wav | -6 / 1–18 | same |
| Confirmed unguarded contact (`character.hit`) | combat/impact_01.wav–03.wav | -6 / 1–28 | One per attack/target; max 6; no sound on rejected contact |
| Confirmed guard contact (local combat result, not damage) | combat/impact_01.wav–03.wav | -12 / 1–28 | **Proxy**; pitch 0.85–0.95; mutually exclusive with unguarded impact |
| Resolved miss/whiff (no contact), or dodge cloth | combat/dodge_cloth_01.wav–03.wav | -12 miss, -9 dodge / 1–28 | **Miss proxy**; one per action; never trigger a miss on confirmed hit; max 6 |
| Body hits ground after downing (`character.downed` supplies context only) | combat/body_fall_01.wav–03.wav | -6 / 1–28 | One on first ground contact per fall; max 4; no replay each ragdoll step |
| Vehicle engine running | vehicle/engine_idle.wav; vehicle/engine_load.wav; vehicle/engine_rev.wav | -5 each / 2–65 | Per vehicle blend 3 layers by rpm_norm/load_norm, max 4 nearby vehicles; no restarts per tick |
| Optional rev sweep one-shot | vehicle/engine_rev_sweep.wav | -6 / 2–65 | Only distinct rev action; avoid doubling loops; max 1 per vehicle |
| Vehicle tire roll | vehicle/tire_dry_slow.wav; vehicle/tire_dry_fast.wav; vehicle/tire_wet_slow.wav; vehicle/tire_wet_fast.wav | -9 each / 1–45 | Crossfade by speed_mps and wetness; mute at rest; max 4 nearby vehicles; dry slow seam merits audition |
| Actual door opens (not just `vehicle.entered`) | vehicle/door_open_01.wav–03.wav | -5 / 1–28 | One per door action; max 4 |
| Actual door latches | vehicle/door_close_01.wav–03.wav | -5 / 1–28 | One per latch; max 4 |
| Vehicle collision (`traffic.collision`) | vehicle/door_close_01.wav–03.wav | -9 / 1–28 | **Proxy** latch transient, pitch 0.65–0.8; only significant confirmed collision; max 2; dedupe collision pair; not a crash recording |
| Active emergency vehicle response (`police.dispatched` context only) | emergency/siren_wail.wav; emergency/siren_yelp.wav | -9 / 3–120 | One pattern per active siren; max 2 nearby emitters; change on mode transition only; stop when inactive |
| Phone tap | ui/tap_01.wav–03.wav | -8 / nonspatial mono | One on accepted interaction; max 2 |
| Notification (`news.published` only if actually shown) | ui/notification_01.wav–03.wav | -8 / nonspatial mono | Max 1; coalesce duplicate UI notices |
| Interaction completion (`interaction.completed` when local feedback warranted) | ui/interaction_01.wav–03.wav | -8 / nonspatial mono | One on success; max 2; avoid duplicate tap |

All point sources mono 3D; UI nonspatial mono; ambient beds stereo nonspatial. Use existing buses `ambience`, `vehicles`, `foley`, `combat`, `ui`, `emergency`, routed to `master`. Variants: stable hash of event/action ID and emitter, avoid last index per emitter/group, pitch variation ±3% footsteps, ±4% impacts/cloth unless proxy override; gain jitter ±1 dB. Never randomize loop pitch except intentional engine RPM behavior. Prefer nearest emitters and player action, fade/cull beyond max distance; don't hard-cut audible loops. Smooth gain and occlusion over 100–200 ms. Leave at least 6 dB summed headroom; use lead mixer and meter, not per-file normalization. These caps and thresholds are recommendations, not engine edits. Use decoded 48 kHz frames: loopStart = start/48000, loopEnd = exclusive_end/48000 in Web Audio seconds; if browser decodes at other rates use seconds, not raw decoded indices. Opus granule trimming verified with FFmpeg, browser decoding/seek not tested; if unsupported use verified original PCM WAV. Do not play Ogg and WAV simultaneously.

Source: issue #7 latest comment, issue #8, contract v0.3, ENGINE-004 PR #5; legacy browser initAudio is still noise/oscillator. No claim that local cue labels currently exist in engine. Dedicated guard/contact material and crash impact are a later work order after master receipt, not supplied here. Audition: assess impact vs guard vs whiff legibility at gameplay volume; compare door proxy vs genuine collision; check loop boundaries and weather blends, low-end masking and siren fatigue. Headphone/speaker audition and actual browser mixer/codec test outstanding.
