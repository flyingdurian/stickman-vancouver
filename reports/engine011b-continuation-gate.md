# ENGINE-011B — continuation gate, 2026-12-04

Status: engineering work in progress; **not a creative or Windows release candidate**. Prior builds and specialist deliveries preserved. Refs #69.

## Verified runtime
Exact source: 16bdaa52d4f85e49e1044e2527a24edf785c4c0f.
CI: https://github.com/flyingdurian/stickman-vancouver/actions/runs/47422131667
Import, smoke, Linux and Windows exports, packaged Linux keyboard-control test, encrypted artifact upload succeeded. Existing controls: 24/24. No script errors or shutdown leak detected. ART007 checksums verified in CI.
- Front scores 0.713 (stage 1), 1.0 (stage 2) after separate reinforced collisions. Rear 0.454 (stage 1). Five physical detached components: both headlamps, front bumper, hood, left taillamp.
- Eleven distinct panel/crate or crate/crate secondary contacts; three crate-to-crate contacts including relative speeds 5.80 and 7.36 m/s. Weak and hard barriers behave differently. Parked entry/exit, separate front impacts, holding throttle without repeated damage and rear exit stability passed.
- Previous failing rear-control run 47421406502 missed narrow fixture due to vehicle drift; fixture widened from 4.5 to 8.4, not damage inflation.
- Continuous gameplay.mp4 generated and hashed in encrypted bundle (d9a39e6fedac9aef922f4d2636eb2470b1c2460252db9c59d7fbaae50dc55613). Capture set to 24 FPS; earlier run median render FPS 14 on software renderer. Latest recording has not been decrypted or visually reviewed. Previous-session transfer key unavailable here; no claim of delivered/verified Windows package.

## Further work committed
Supplemental fail-closed evidence checker 8c1bab3639755fcaef36ba43d037f2b5dc42c25a. New normal-input test probes a38d579f057f12780fe4ac0e57b9bf7d3f0c0156 and a59e830af8cea08259fe1976f1bca1b80826320d: distinct cargo contact, exact J-J-K and J-L chains, timed B parry and same-target counter. New probes not yet validated; 24/24 refers to preceding runtime run only.

## Acceptance / creative playtest criteria (not yet passed)
1. Uninterrupted ordinary driving: independently demonstrate front, rear, left, right and corner deformation; repeated separate impacts progress stages, parts detach only once, steering and propulsion worsen, safe entry/exit, reset restores vehicle.
2. Weak-panel breakthrough causes visible secondary cargo-to-cargo collisions; reinforced wall stops vehicle. No repeated damage from stationary throttle.
3. J-J-K and J-L each connect on a valid same target with readable authored transitions and recovery; whiffs, interruption and guard do not produce illegitimate chains. Four directions and grounded variants actually contact.
4. Timed B press produces clear parry, real temporary guard opening and one eligible same-target +30 percentage-point critical opportunity; early/late/away/stamina/commitment negatives, ordinary hold guard, expiry and consumption demonstrated. No guaranteed critical.
5. Side-specific limb wounds are visually obvious and change attack/movement performance; recovery/guard/compound feedback remain readable, actual contact resolves once.
6. Three distinct NPCs visibly differ in movement, attack selection, telegraphs, defense and recovery; demonstrate paddle equip, contacts, reach/poise and recovery tradeoffs.
7. Continuous gameplay footage reviewed for responsiveness, readable effects and actual outcomes. Record capture and measured render FPS; do not misrepresent duplicates as smooth gameplay.
8. Independently verify Windows-only package with executable and checksums, no editor requirement, private delivery; no formal creative retest or merge until evidence gates satisfied.

Open issue #69 remains open. No prior build overwritten or self-merge performed.
