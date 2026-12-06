# Lead Developer — live checkpoint (2026-12-05 PST)
**Active:** ENGINE-015 #104 / draft #110, work/engine-015-rainline-08 HEAD 865b3b8966cf56b99e52cbb73ca6e4c43a3fa259. No Yard08 release. No local Godot/direct Git DNS previously available; Actions/connector used.

**Specialists:** Exact five deliveries staged 28347ed923498d72a2f766698469efed31123d81: ART012 #111 @86dd3d1e, ART013 #114 @c525fd3b, GP006 #113 @31a781ad, SIM008 #115 @dc40cfa9, AUDIO008 #112 @b44966b2. Audio ZIP CRC+246 hashes, 71 exact PCM24/16 pairs. ART013 #117 @c42a49d7 exact 26-file v0.4 tree staged e65918a5; 25 checksums, four 11kg pieces, .0245m plastic, exact dent proxies. All specialist PRs open.

**Verified:** Input/F1 run47599226692 PASS; parked cycle corrected run47605764844 PASS. f0589851 run47605955188 failed NPC high-kick fairness; faff817b restored >=.30s NPC warning without changing player snap, added 51 GLB import/checksum gate. Full run47612307951 PASS. 96d7dae13d5fd01d75152b4b4a93b1774848c9fd run47612830089 FAIL only character_vehicle_contact (53/54 slice, 23/23 primary, 36/36 regression, NPC fairness zero violations). Three actual throws hit floor but not sedan. No gate removed.

**New source commits, pending runtime proof:**
- 96d7dae1: actual A/D pin constraint swing, measured radial travel/tangent, K authored slam, actual mass/COM speed/work grip budget, stable ground-contact recovery, F1 hints.
- e0983714492ace0a52f4a5d4722d7cac4bac6405 run47613191677: mounted ART013 child convex bodies, protected static facade, separated solver episodes, 1.4m isolated ground socket with exact indexed collision and lower substrate, default freeplay only; old bays intact.
- 9e38acea84b050b1388387c3e58aaa6cb8aa4a2b run47613418688: actual four W0 tire cylinders from live pivots, raised body proxy nominal .15m, detach removes wheel collider, gravity tilt after wheel loss.
- 20491e7532e27e350d62a34dea41cf749fd1420c run47613694690: registered sheet bodies, actual collider-shape identity/energy/clearance/overlap gates and confirmed compressed proxy/visual swap.
- 865b3b89 run47613863309: fixed 9kg legacy impulse conversion to nominal 50kg basis (maintain prior throw at reference strength; actual mass/speed/work caps remain). Six additive input/assembly tests, expected 60 slice. All four new runs IN PROGRESS at checkpoint.

**Next:** Inspect latest #47613863309 and isolate intermediate failures. Require actual ordinary-input swing/slam, launch-to-sedan, stable landing, physical facade release, actual ground dent/contact and sheet pass-under (assembly checks alone insufficient), damaged wheel/chassis clearance and full inherited regressions. Generic non-grip power launch aggregate budget, gear/FX fit and persistent structural state still incomplete. Verify no spurious recovery/clamp or duplicate energy. Independent QA then private Windows candidate only after full substantial improvement. No micro-playtest or self-merge.

**Preserved:** Yard07 b19d432916409f23f5293bce039c48ab8bbea126 #90/#96 CI47545002380 266/266, ZIP libfile_e2077e39ff488191a288366e95099751, evidence libfile_2feed1b0295c81919f0c5bb74573e9aa; QA #103 full HOLD, targeted Linux PASS; native Windows/audio/hardware/soak/creative gates unresolved.
