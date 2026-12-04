# ENGINE-007 evidence — 0.6B
CI run [47383538586](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47383538586), job 145217699376, source commit 6507882af14da8016b95989294b376e2bd8e4dd1: SUCCESS. Editor/templates pinned official SHA512 checked. Asset/data/audio hashes below. Native source and exported Linux each passed **13 assertions** (rig, audio loads, catalogue, contact, retaliation, no heal, visible drop, pickup credit, reward dedupe, shop/equip, wall fracture, reset, audio starts); repeated exact exported Linux --headless -- --toybox-test locally, exit 0, same results. Runtime fixtures include direct HP/position setup for recovery and reward; not normal-control terminal loot evidence. Web actual W/J keyboard run 6 attacks/6 contacts, Brace counter hit, player HP93, enemy HP15, no page errors and no script errors. Software WebGL sampled 5 FPS; not a hardware GPU or native parity benchmark. Linux fixture logged 145 fps headless only; not graphical performance. Actual captured Web-playtest.png recovered from encrypted archive.

## Delivery
Encrypted artifact ID 15866840600, ciphertext archive SHA256 84ab4317bf109833ac8a086f73adccc4f3561839d02111a18b79674241a22456, recovered plaintext archive SHA256 91d5b73e0e1847da39c7688db93019c1a03b3148a8cff0ef7cb1b202088b49c9. Exact 13 included export files matched CI SHA256SUMS; two referenced log files import.log/runtime.log omitted by bundle packaging (actual logs retained in CI and excerpt below). ZIP CRC passed for three re-packaged director deliveries. Private Library folder /STICKMAN VANCOUVER Builds:
- STICKMAN_VANCOUVER_06B_Windows.zip 34,200,370 bytes SHA256 146c545e7855191dbeefe3eca163e69f79f6f4cd42dfc8513564ce9c89f9dd0d; executable SHA256 1d5894fd25eca23211af3482a670856afe46915c7fdae0984d6c394ece7d82bf.
- STICKMAN_VANCOUVER_06B_Linux.zip 26,926,120 bytes SHA256 de913845f54d7f63049089f2126a987493c49a79db1a35c7fb01ea204fa8c9b3; executable SHA256 08122a6189566659c09c019cdfd7ba3ba486f366ffe7da649716e9d5da4d6717.
- STICKMAN_VANCOUVER_06B_Web.zip 9,731,602 bytes SHA256 21ab3a66a53468f9cff25e25d3dcb7c75c4e410379ef1ecc1fa33e2e235853cd; exact CI Web files + local launcher requiring Python3, not hosted. Local launcher not executed; CI loopback launch tested.

## Local graphical check and unresolved defects
Recovered Linux executable launched on Xvfb with software GL; normal A/S approach, E entry, W throttle, E exit attempt. Screenshots confirmed camera moved with vehicle and collision-area positioning, vehicle remained 100%, E said Exit blocked. This is not evidence damage or bumper detach works; car speed/contact callback, both-side exit/obstacle policy need investigation. Dummy audio fallback due ALSA device absent; only cue loads and source starts verified. Native packaged exit produced ObjectDB/resource leak; test returns success but shutdown leak unresolved. T resets scene; no disk persistence. No Windows launch, real GPU, audio listening or long soak. Distinctive visuals provisional, court intentionally basic. Actual gear, weapon variety, combat feel, rare encounter distinction and creative approval pending. Native/Web independent QA HOLD.

## Selected actual CI log lines
```text
2026-12-04T17:07:40.7584239Z ASSET_VERIFIED stickman_base.glb 1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31
2026-12-04T17:07:40.7585086Z ASSET_VERIFIED sedan.glb 043151a08fb339fed528e4817e884f03172ec411d5e9887ef02ab51095cd58a0
2026-12-04T17:07:40.7585783Z ASSET_VERIFIED toy_wall_intact.glb 60e689fdea47909799ba66d9ced754327233e980c3448f57d455930a063f1fae
2026-12-04T17:07:40.7586514Z ASSET_VERIFIED toy_wall_fragments.glb 32111056eb5c94256e6d6c5cb1c10788a4bf256b8683f2da446bfe5b46f8a6f0
2026-12-04T17:07:40.7587180Z ASSET_VERIFIED front_bumper_fixture.glb f589540a61efbe757d929e11aee136662aeefc8be6aef2647c82ec664e80dfe7
2026-12-04T17:07:40.7587759Z ASSET_VERIFIED ridge_helmet.glb b24eef0746e7fb99d7a5c9cbe2e12009fff0b71f4956c49da8d32f96e8605f8a
2026-12-04T17:07:40.7588305Z ASSET_VERIFIED harbour_guard.glb 26753cda54aaf89ee6be891667f6766fa22c16f141f92a022cd2e3038a32d615
2026-12-04T17:07:40.7588853Z ASSET_VERIFIED pulse_cuff_L.glb 10635cbeb2ead48bc125b87ef4ae4a65f7827f0b71f5646163e2b897889314e8
2026-12-04T17:07:40.7589348Z ASSET_VERIFIED angry.glb 22c51c0e214a753f47ee4c26d7aeb60d9c59e762ffb78eab5c191721b717b6df
2026-12-04T17:07:40.7589867Z ASSET_VERIFIED dazed.glb c3d72ceaeb6fcd8317579d7e4f643516c5a67ffcea87ed0f0ec98a56c4987056
2026-12-04T17:07:40.7590355Z DATA_PINNED catalog.json 95f53906f740451bc1d57d3536f337594cce7aa3cc415ef5688d5cfa3ac3f9f7
2026-12-04T17:07:40.7590881Z DATA_PINNED opponent_archetypes.json 8a3e95dd1c1823b437887593ff333339e7e9fc94d3fafd479ea5a6407bd01dc4
2026-12-04T17:07:40.7591439Z AUDIO_VERIFIED punch c320dd30d4a9e70056d34366f5e53ece7cfa4611a92c38004092285970ff4dd8
2026-12-04T17:07:40.7591887Z AUDIO_VERIFIED guard 87436ba17b055cb58a62bc2456a7b8f704b04ab0d7066f060680bad55ff79a64
2026-12-04T17:07:40.7592325Z AUDIO_VERIFIED fall c9c04d6b6028be1d5187c458882fd2b39a8257d5aa50909609325284be41ae9c
2026-12-04T17:07:40.7592807Z AUDIO_VERIFIED wood 141f35a3166d5e22d09e8340a9f8ef99ad9f8f1d3db9e20a657223bd804863e0
2026-12-04T17:07:40.7593274Z AUDIO_VERIFIED pickup 953b28b1e00d6d868618a6c1ec24caa200986b612a6ee39d8e591b3a27c8677a
2026-12-04T17:07:40.7593736Z AUDIO_VERIFIED shop 67f051bfae3c51db7aea70472b4898dc3d161466191e46ad4b4a12d661863a8c
2026-12-04T17:07:40.7594176Z AUDIO_VERIFIED toy 8ed8730ec867b010e3624c409033849e242cf29e039c8c60ecf444510f52b383
2026-12-04T17:07:40.7594618Z AUDIO_VERIFIED car_heavy 2f4a71ff6b3d67a20a59d326abfdb3fd80ea784d85137ca1b13c9009ca4506fc
2026-12-04T17:08:20.8119475Z TOYBOX_READY version=4.5.1-stable (official) web=false catalog=10 sim=3 audio=8 engine_setting=Jolt Physics
2026-12-04T17:08:21.2652412Z TOYBOX_TEST rig_import=true
2026-12-04T17:08:21.2653041Z TOYBOX_TEST audio_loaded=true
2026-12-04T17:08:21.2653313Z TOYBOX_TEST authored_catalog=true
2026-12-04T17:08:21.2653613Z TOYBOX_CONTACT player->toybox.brace hp=65 heavy=false
2026-12-04T17:08:22.1346090Z TOYBOX_CONTACT toybox.brace->player hp=93
2026-12-04T17:08:22.4312841Z TOYBOX_TEST contact=true
2026-12-04T17:08:22.4313559Z TOYBOX_TEST retaliation=true
2026-12-04T17:08:23.7698647Z TOYBOX_METRICS attacks=1 hits=1 npc_hits=1 cash=60 drops=0 wall=65 car=100 audio=3 fps=145.0
2026-12-04T17:08:24.0529336Z TOYBOX_RECOVERY id=toybox.brace hp=57 engaged=true
2026-12-04T17:08:24.4324248Z TOYBOX_TEST recovery_no_heal=true
2026-12-04T17:08:24.4327108Z TOYBOX_DROP key=arena.0.toybox.brace item=gp.boots.grip credits=35
2026-12-04T17:08:24.4327950Z TOYBOX_TEST visible_drop=true
2026-12-04T17:08:24.4328336Z TOYBOX_PICKUP key=arena.0.toybox.brace cash=95
2026-12-04T17:08:24.4329381Z TOYBOX_TEST pickup_credit=true
2026-12-04T17:08:24.4329745Z TOYBOX_TEST reward_dedupe=true
2026-12-04T17:08:24.4343285Z TOYBOX_TEST shop_equip=true
2026-12-04T17:08:24.7637210Z TOYBOX_WALL hp=25
2026-12-04T17:08:25.5161691Z TOYBOX_FRACTURE chunks=8
2026-12-04T17:08:25.5162202Z TOYBOX_WALL hp=-15
2026-12-04T17:08:25.5162497Z TOYBOX_TEST art_fracture=true
2026-12-04T17:08:26.1041409Z TOYBOX_TEST reset_preserves_progress=true
2026-12-04T17:08:26.1042043Z TOYBOX_TEST audio_starts=true
2026-12-04T17:08:26.1042402Z TOYBOX_RESULT pass=true failures=[]
2026-12-04T17:08:35.3188693Z 08122a6189566659c09c019cdfd7ba3ba486f366ffe7da649716e9d5da4d6717  ./Linux/stickman_toybox_06b.x86_64
2026-12-04T17:08:35.3195838Z 667416a2f6f8122f9eac8c2966f5922149530da2d6ec5b52639b350a4239f967  ./Web/index.pck
2026-12-04T17:08:35.3197370Z 6498359ba889796a0d95a2f71113ac184badc0f2d84cf28f4103c7e399d2d547  ./Web/index.wasm
2026-12-04T17:08:35.3199313Z 1d5894fd25eca23211af3482a670856afe46915c7fdae0984d6c394ece7d82bf  ./Windows/stickman_toybox_06b.exe
2026-12-04T17:08:40.9235035Z WARNING: ObjectDB instances leaked at exit (run with --verbose for details).
2026-12-04T17:08:40.9237583Z ERROR: 1 resources still in use at exit (run with --verbose for details).
2026-12-04T17:08:40.9329843Z TOYBOX_READY version=4.5.1-stable (official) web=false catalog=10 sim=3 audio=8 engine_setting=Jolt Physics
2026-12-04T17:08:40.9330318Z TOYBOX_TEST rig_import=true
2026-12-04T17:08:40.9330583Z TOYBOX_TEST audio_loaded=true
2026-12-04T17:08:40.9330876Z TOYBOX_TEST authored_catalog=true
2026-12-04T17:08:40.9331166Z TOYBOX_CONTACT player->toybox.brace hp=65 heavy=false
2026-12-04T17:08:40.9331507Z TOYBOX_CONTACT toybox.brace->player hp=93
2026-12-04T17:08:40.9331774Z TOYBOX_TEST contact=true
2026-12-04T17:08:40.9332002Z TOYBOX_TEST retaliation=true
2026-12-04T17:08:40.9332388Z TOYBOX_METRICS attacks=1 hits=1 npc_hits=1 cash=60 drops=0 wall=65 car=100 audio=3 fps=145.0
2026-12-04T17:08:40.9332781Z TOYBOX_RECOVERY id=toybox.brace hp=57 engaged=true
2026-12-04T17:08:40.9333067Z TOYBOX_TEST recovery_no_heal=true
2026-12-04T17:08:40.9333386Z TOYBOX_DROP key=arena.0.toybox.brace item=gp.boots.grip credits=35
2026-12-04T17:08:40.9333713Z TOYBOX_TEST visible_drop=true
2026-12-04T17:08:40.9334003Z TOYBOX_PICKUP key=arena.0.toybox.brace cash=95
2026-12-04T17:08:40.9334314Z TOYBOX_TEST pickup_credit=true
2026-12-04T17:08:40.9334557Z TOYBOX_TEST reward_dedupe=true
2026-12-04T17:08:40.9334813Z TOYBOX_TEST shop_equip=true
2026-12-04T17:08:40.9335065Z TOYBOX_WALL hp=25
2026-12-04T17:08:40.9335301Z TOYBOX_FRACTURE chunks=8
2026-12-04T17:08:40.9335527Z TOYBOX_WALL hp=-15
2026-12-04T17:08:40.9335734Z TOYBOX_TEST art_fracture=true
2026-12-04T17:08:40.9336011Z TOYBOX_TEST reset_preserves_progress=true
2026-12-04T17:08:40.9336283Z TOYBOX_TEST audio_starts=true
2026-12-04T17:08:40.9336794Z TOYBOX_RESULT pass=true failures=[]
2026-12-04T17:09:10.0828699Z browser: log TOYBOX_READY version=4.5.1-stable (official) web=true catalog=10 sim=3 audio=8 engine_setting=Jolt Physics
2026-12-04T17:09:14.5768364Z browser: log TOYBOX_CONTACT player->toybox.brace hp=65 heavy=false
2026-12-04T17:09:15.1553616Z browser: log TOYBOX_METRICS attacks=1 hits=1 npc_hits=0 cash=60 drops=0 wall=65 car=100 audio=1 fps=5.0
2026-12-04T17:09:15.5435579Z browser: log TOYBOX_CONTACT player->toybox.brace hp=55 heavy=false
2026-12-04T17:09:16.5033553Z browser: log TOYBOX_CONTACT player->toybox.brace hp=45 heavy=false
2026-12-04T17:09:17.3097460Z browser: log TOYBOX_CONTACT player->toybox.brace hp=35 heavy=false
2026-12-04T17:09:18.3150792Z browser: log TOYBOX_CONTACT player->toybox.brace hp=25 heavy=false
2026-12-04T17:09:19.3310047Z browser: log TOYBOX_CONTACT player->toybox.brace hp=15 heavy=false
2026-12-04T17:09:19.5322172Z browser: log TOYBOX_METRICS attacks=6 hits=6 npc_hits=0 cash=60 drops=0 wall=65 car=100 audio=6 fps=5.0
2026-12-04T17:09:20.7640600Z browser: log TOYBOX_CONTACT toybox.brace->player hp=93
2026-12-04T17:09:24.0017506Z WEB_TOYBOX_RESULT actual_keyboard_contact=true retaliation=true page_errors=0
2026-12-04T17:09:31.8613807Z 91d5b73e0e1847da39c7688db93019c1a03b3148a8cff0ef7cb1b202088b49c9
2026-12-04T17:09:34.6534261Z SHA256 digest of uploaded artifact zip is 84ab4317bf109833ac8a086f73adccc4f3561839d02111a18b79674241a22456
2026-12-04T17:09:35.0536626Z Artifact encrypted-06b-director-transfer.zip successfully finalized. Artifact ID 15866840600
2026-12-04T17:09:35.0537589Z Artifact encrypted-06b-director-transfer has been successfully uploaded! Final size is 71047151 bytes. Artifact ID is 15866840600
```
