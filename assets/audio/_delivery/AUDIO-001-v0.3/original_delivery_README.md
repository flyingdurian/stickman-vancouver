# AUDIO-001 v0.3 — delivery to lead developer

**Disposition:** 61 original 48 kHz / 24-bit PCM WAV candidates, seven exact requested manifest paths; 16 loops, 45 one-shots. Automated tests passed; subjective audition, runtime integration and creative acceptance remain outstanding. No branch or PR; direct Git clone failed DNS and binary upload path was unavailable. ZIP is the fallback required by AGENTS.md. Do not merge the review folder into production. No changes to browser lab or contracts.

## Integration handoff
Extract `assets/audio/` relative to repository root. The seven `manifest.json` files enumerate every WAV, exact source path, channel count, sample frames, loop metadata, hash, proposed gain/attenuation, asset-local event IDs, provenance and limitations. Review proposed interpretations separately. Do not overwrite existing accepted assets without lead review. `delivery/` contains review-only source, loop samples, cue sheets and evidence; it is not runtime content. Preserve the source and validation metadata for reproducibility.

## Audition order
1. Rain/harbour: `rain_harbour_loop_seams.wav` (four 4-second excerpts); the exact join is at 2 seconds into each excerpt. Listen for seam, repetitive drops, traffic believability and water character.
2. Vehicles: `vehicle_loop_seams.wav` (seven excerpts). Listen for RPM continuity, mechanical texture, wet/dry tires, layer tonal consistency. The engine layers use one coherent approximate four-cylinder character; runtime crossfades, pitch and load mapping are not tested. The dry-slow tire seam has the largest 50 ms RMS delta (2.44 dB) and warrants listening.
3. `other_loop_seams.wav` for emergency and Vancouver texture. Sirens are fictional stylizations, not authentic jurisdiction recordings. Crossing texture is ambient, not a replica of an accessibility crossing signal. No field recordings were used.
4. `one_shot_variations.wav` for the 45 transients. Check material distinctions, door mechanical body, impacts, UI character and absence of abrupt tails. Use cue JSON for exact positions. Repeat on headphones and speakers, then audition in engine at runtime gains and overlapping voices. These review samples are not part of the runtime manifest.

## Objective evidence
All source WAVs were read back and checked for PCM format, 48 kHz, peak <= -1 dBFS, estimated 4x true peak <= -1 dBTP, clipping, loop boundary first-difference ratio <= 1.5 of interior 99th percentile, and one-shot digital-zero endpoints. All manifests match files and SHA256, channel counts, loop endpoints; all assets and IDs unique; 4 footstep variations per surface. Peak and seam checks do not establish perceived seamlessness, real-world fidelity or sound design quality. No listening was performed by the contributor. Product v3.0 explicitly permits procedural prototype audio but requires listening approval to pass the quality gate.

## Reproduce
`python delivery/generate_audio.py /path/to/fresh/output` using dependencies in license note. This regenerates WAVs, manifests and initial objective tests; review samples and manifest integrity supplement were generated separately by `delivery/package_audio.py` (adjust its root path for local use). File hashes are verified against this archive, and reproducibility across different numerical/library versions is not guaranteed.
