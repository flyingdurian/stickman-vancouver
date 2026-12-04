# AUDIO-003 v0.3 — Physics and dense-street bank
**Status:** actual original assets delivered and objectively tested; proposed IDs/paths pending lead approval; not integrated, not creatively accepted. Issue #19 and ENGINE-005B #17. Prior AUDIO-001/002 archives retrieved and verified by lead; not retransmitted or modified.

## Paths and contents
- `assets/audio/physics_crowd/v0.3/manifest.json`: 49 original 48 kHz 24-bit PCM WAV masters, each exact path, seed, hash, duration and loop bounds. Mono point sources, stereo beds.
- `assets/audio/runtime/v0.3/audio003/manifest.json`: 49 48 kHz PCM16 WAV derivatives (33.33% smaller audio payload than masters, no lossy codec dependency; 43 one-shots, six loops). All loop end indices exclusive, no rate conversion. This is a separate additive bank, not a replacement of prior manifests.
- `assets/audio/_delivery/AUDIO-003/`: deterministic generator, event map, source-use note, validation JSON, SHA256SUMS.txt, audition reel and cue timestamps. Review-only files are not runtime assets.

## Reproduce and verify
From repo root after extracting: `python assets/audio/_delivery/AUDIO-003/generate_audio.py /tmp/audio003-check` (Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, soundfile 0.13.1). Outputs may differ in cross-platform floating-point arithmetic; supplied archive is authoritative. Verify supplied bytes from extraction root: `sha256sum -c assets/audio/_delivery/AUDIO-003/SHA256SUMS.txt`. Independent ZIP CRC verification before delivery. All source/runtime paths and hashes validated after decoding. Source IDs are proposed local audio IDs, not approved world event names.

## Validation and limitations
49/49 paired source/runtime checks pass: sample rate, format, channels, finite samples, no clipping, DC, endpoints/loop seams, frame equality and bounded PCM16 quantization error. Runtime max sample peak -3 dBFS; estimated 4x true peak -2.8902 dBTP. Worst loop boundary delta 0.003174 FS; worst 20 ms boundary RMS difference 0.052 dB. Exact hashes unique and within-group waveform correlation checked, not a substitute for perceptual variation. See per-asset validation for thresholds and evidence. Source algorithms use filtered noise, resonances and stochastic grains, no samples/recordings. All gain values are local suggestions. The crowd beds are synthetic textures, not identifiable voices or actual Vancouver recordings; perceived naturalness is unverified.

25.66-second audition reel contains representative variants, actual loop-seam excerpts (join at 1 second within each loop excerpt), and combined crowd texture. See audition_cues.json for timestamps. Assess guard vs contact vs whiff, car light vs heavy, tumble vs landing, prop contrast, fictional door/glass character, scrape continuity, crowd density and lack of intelligible voices; audition over rain/harbour and footsteps, not just in isolation. Headphone/speaker listening not performed, browser playback/mixer not performed, stress test at 250 NPCs not performed. Peak-safe files do not guarantee summed mix headroom. Lead owns integration, thresholds and mix; creative director approves listening.

No new contract event or engine architecture proposed; only isolated paths and audio-local cue IDs for lead approval. No edits to prior banks, shared contracts, or engine. P0/P1 milestone acceptance remains lead/QA-owned.
