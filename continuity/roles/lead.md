# Lead Developer — live checkpoint (2026-12-06 PST)
**Active:** ENGINE-015 #104 / draft #110, work/engine-015-rainline-08 HEAD 6434f526620f48d0ee22d57d3cb1030e986b7d2e verified. CI47671886896 in_progress; full regression requested. Godot via Actions, no local runtime; not release.

**Specialists:** Five staged 28347ed9: ART012 #111 @86dd3d1e, ART013 #114 @c525fd3b, GP006 #113 @31a781ad, SIM008 #115 @dc40cfa9, AUDIO008 #112 @b44966b2. Audio ZIP CRC+246 hashes,71 exact PCM pairs. ART013 #117 @c42a49d7 26-file v0.4 staged e65918a5:25 checksums,four 11kg pieces,.0245m plastic,indexed dent proxies. SIM008 #118 @1df65e48 and GP006 #119 @785e65a8 admitted16 exact blobs e4cf622b. Specialist PRs open.

**Verified:** GP51/SIM41 CLI+stage pass. d2c63d07 fixed socket(-.25,0,-.65), unchanged geometry/depth/120/420J/substrate/solver; CI47659754678 80.0077J linked. 0cfdf952 CI47662528419 69/70, burst fixed via NPC-only query bit, group/facade/sheets pass; first-frame grip breaks .70–.97m.

**Latest completed:** c014f023 CI47669271369 job146144341239 FAIL69/70 only dent red. Passive grip initialization and paired collision exceptions verified: no breaks across12 trials, repeated slams in epochs42/44/49/51. Best epoch51 trial9 two slams=109.994737J linked/112.432J total,12 accepted episodes, actual stable landing/recovery, HP110→81→52; no dent. All five additional suites PASS (legacy_main,legacy_regression,legacy_gate,extra,chain); full source status slice=1 all others=0. Foundation26/26,support8/8,mobility12/12. Remaining positioning issue: recovered NPCs drift outside socket, block direct return route; player stagger during pursuit. No matched angle A/B yet.

**Follow-up:** 6434f526 changes only ordinary-control test navigation: bounded adaptive retreat to opposite edge, sidestep around blocking NPC, wait real pursuit/readiness, four additional eastern-route variants, fallback after existing routes. All 12 original approaches retained, no reset within accumulation, no NPC transform/damage writes or runtime rules/force/threshold changes. Still unverified.

**Next:** Check exact new CI; inspect same-epoch subtotal >=120J plus real proxy-confirmed stage, preserve all primary+regression gates. If route fails, targeted specialist review or additional existing NPC in same epoch per SIM acceptance. Character-driven facade and sector reload persistence (unimplemented) remain. No QA/packaging until gates pass; fresh encrypted transfer, independent QA then Director; no self merge.

**Preserved:** Yard07 b19d4329 #90/#96 CI47545002380 266/266, ZIP libfile_e2077e39ff488191a288366e95099751, evidence libfile_2feed1b0295c81919f0c5bb74573e9aa; QA #103 HOLD, targeted Linux PASS; Windows/audio/hardware/soak/creative unresolved.
