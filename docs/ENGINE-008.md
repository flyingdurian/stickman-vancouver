# ENGINE-008 — 0.6C Physics Feel
Development checkpoint, creative and independent QA HOLD. Source commit 9041e5175637e07454437a224a48e655cf096c94, base ENGINE-007 evidence 733ebc798e9aee348cdd56980b479c8df91a6d39. 0.6A and 0.6B exact archives retained. Main unchanged. Godot 4.5.1 official checksum-pinned toolchain; same Jolt setting and original assets as #45.

## Motivation and actual changes
Director Windows 0.6B reported spinning/no usable driving and stiff combat. Independent QA #33 report at 8483f909a6412482dff29483d8609132348df930 established C01 parked entry/exit destruction 2/2, C02 intermittent wood.wav/AudioStreamPlaybackWAV shutdown leak, visible loot, both-opponent retaliation, guarded damage and wall fracture. Local baseline graphical Linux X11 check reproduced sharp rotation with steering and car still 100% after attempted collision; no baseline instrumented trajectory, Windows root cause not isolated.
- Force-based arcade longitudinal traction, lateral damping, speed-dependent target yaw, brake/reverse, low-friction chassis contact, center-of-mass/rotation stabilization. Isolate occupant collision layer/mask; safe two-sided exit search; short transition partner filter. Contact callback uses pre-solver sampled planar speed and actual contact, excludes ground; detach actual imported bumper model as a rigid body and break wall into imported convex fragments. Not suspension/tire contact model, not impulse-normal-specific damage.
- Buffered player light/heavy input, windup/contact/recovery windows, animated skeleton hand + forward tool-tip approximation and five sampled sphere overlap queries per physics step, obstruction ray, one resolution/swing, persistent horizontal knockback, closer camera and bounded floating impact text/shake. NPC counter remains telegraph and range based; exact mesh contact/full limb collision, fully authored animations and guard matrix not proven. Hits can occur at start of contact window; not full motion accuracy. Same rig visible during six invisible jointed rigid proxies, bone global pose overrides, brief recovery blending, explicit joint cleanup; not full active ragdoll, limb limits and get-up polish pending. Existing sound assets and catalogue, reset/pending/claims retained. Stop/clear voices and drain briefly on normal exit; no assertion leak eliminated in all cases.
- Test wall repositioned into forward car lane, fictional 30m court retained; no expansion to city/gear breadth. ART-005 #47 authored motion task created, not yet delivered or integrated.

## Validation: actual gameplay vs fixtures
First source revision b7fac0f63a771e8736b786704959400a7747698f run 47388206431 and seat/audio revision 1fc951f3ab9d4641c2008429cbfcccb592dcbb59 run 47388394412 built/exported but graphical harness timed out after walking past vehicle because release output was buffered; failed control gate, not a gameplay verdict. Corrected project stdout flush (Godot 4.5 docs application/run/flush_stdout_on_print), finer telemetry, sustained key input. Recovered second revision encrypted artifact 15868563176 and verified manifest. Actual local Xvfb/pyautogui ordinary controls on that revision with stdbuf: parked exit no damage, stationary steering yaw 0, forward/turn/brake/reverse/exit, collision integrity 77 and 8 fragments, far miss, light contact HP65, heavy contact HP36 and same-rig fall/recovery, retaliation and guard reduced damage (81->79). Not final binary; corroboration only.

Final run [47389018069](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47389018069), job 145237024799, SUCCESS. Pinned GLB/data/audio checks. Native headless smoke 4/4 and exact recovered Linux headless smoke 4/4. Actual packaged Linux X11/Xvfb graphical keyboard run 18/18 including parked exit without damage, idle steer no spin, forward 2.67 m / yaw -0.06795 rad (3.89 deg) / 3.56 m/s, W+D turn 0.1523 rad (8.73 deg) relative to prior sample, brake to essentially zero, reverse -3.12 m/s, exit, preimpact 4.64995 m/s crash -> HP77, bumper detach, 8 fragments, far whiff, light contact, same-rig heavy fall, HP36 preserved on recovery, actual retaliation, reset, no script error or exit leak in this run. Graphical software GL engine FPS samples 19-28, not target hardware benchmark. Trace HUD shows speed and integrity. No fixture positioning or state writes in keyboard run. No claim broad hit rate, Windows graphical launch, subjective satisfaction, actual sound output (dummy), full A07/obstruction/guard/loot/shop purchase regression, long soak, blocked both sides or 2-vehicle collisions; retained prior systems not fully retested. Web export deliberately omitted this milestone. No hosted portal, no public plaintext build artifact, no paid services. Creative HOLD.

## Private delivery
Encrypted transfer archive ID 15867309312 digest ae61c469716f1c81882f3b6f8b92c2988445ca3826150fe04589fc409d7faf6a; plaintext CI archive SHA256 cae9f966748b8c545cd0de6f4de416be2c5e2d83e907802fae9826e8bf4f19f7. All 12 listed files verified, ZIP CRC passed.
- Director `/STICKMAN VANCOUVER Builds/STICKMAN_VANCOUVER_06C_Windows.zip` 34,209,189 bytes SHA256 70145ee3189e16f140ddbc5a5034ba191171589886fa4fb050b42aac469a5317, Windows x64 EXE SHA256 bfdd939ea1c0035729614f27e46c730c71914a8c32a83ada9b8d4338be309cf0. ZIP includes exact EXE and explicit test README. Windows exported, not run on Windows. No editor required.
- QA only `/STICKMAN VANCOUVER Builds/STICKMAN_VANCOUVER_06C_QA_INTERNAL.zip` 27,365,962 bytes SHA256 028f2a1fcd263fae0874d45fa524bc3acc2b0b305cc7328a876a6b86fa1579e8. Exact Linux EXE SHA256 78fa53fc23ac196951094394a79bdd46b37c9d07e5a847cf90efb2abb8e7caab; raw CI logs, screenshots, results JSON, original manifest and local smoke. CRC checked. Not director delivery.
- Controls WASD, Shift sprint, Space jump/brake, J light, K heavy, B guard, E collect/drive/exit, I shop, T reset, V preview, Escape quit.

## Actual selected CI log excerpts
```text
2026-12-04T17:37:42.2308124Z ASSET_VERIFIED stickman_base.glb 1c7eab52f96091421fd71601140d24c6e5b97405a5f5ac02c473e6f2b8005b31
2026-12-04T17:37:42.2309797Z ASSET_VERIFIED sedan.glb 043151a08fb339fed528e4817e884f03172ec411d5e9887ef02ab51095cd58a0
2026-12-04T17:37:42.2311111Z ASSET_VERIFIED toy_wall_intact.glb 60e689fdea47909799ba66d9ced754327233e980c3448f57d455930a063f1fae
2026-12-04T17:37:42.2312706Z ASSET_VERIFIED toy_wall_fragments.glb 32111056eb5c94256e6d6c5cb1c10788a4bf256b8683f2da446bfe5b46f8a6f0
2026-12-04T17:37:42.2314106Z ASSET_VERIFIED front_bumper_fixture.glb f589540a61efbe757d929e11aee136662aeefc8be6aef2647c82ec664e80dfe7
2026-12-04T17:37:42.2315421Z ASSET_VERIFIED ridge_helmet.glb b24eef0746e7fb99d7a5c9cbe2e12009fff0b71f4956c49da8d32f96e8605f8a
2026-12-04T17:37:42.2316639Z ASSET_VERIFIED harbour_guard.glb 26753cda54aaf89ee6be891667f6766fa22c16f141f92a022cd2e3038a32d615
2026-12-04T17:37:42.2317946Z ASSET_VERIFIED pulse_cuff_L.glb 10635cbeb2ead48bc125b87ef4ae4a65f7827f0b71f5646163e2b897889314e8
2026-12-04T17:37:42.2319334Z ASSET_VERIFIED angry.glb 22c51c0e214a753f47ee4c26d7aeb60d9c59e762ffb78eab5c191721b717b6df
2026-12-04T17:37:42.2320611Z ASSET_VERIFIED dazed.glb c3d72ceaeb6fcd8317579d7e4f643516c5a67ffcea87ed0f0ec98a56c4987056
2026-12-04T17:37:42.2322005Z DATA_PINNED catalog.json 95f53906f740451bc1d57d3536f337594cce7aa3cc415ef5688d5cfa3ac3f9f7
2026-12-04T17:37:42.2323325Z DATA_PINNED opponent_archetypes.json 8a3e95dd1c1823b437887593ff333339e7e9fc94d3fafd479ea5a6407bd01dc4
2026-12-04T17:37:42.2324482Z AUDIO_VERIFIED punch c320dd30d4a9e70056d34366f5e53ece7cfa4611a92c38004092285970ff4dd8
2026-12-04T17:37:42.2325704Z AUDIO_VERIFIED guard 87436ba17b055cb58a62bc2456a7b8f704b04ab0d7066f060680bad55ff79a64
2026-12-04T17:37:42.2326874Z AUDIO_VERIFIED fall c9c04d6b6028be1d5187c458882fd2b39a8257d5aa50909609325284be41ae9c
2026-12-04T17:37:42.2327932Z AUDIO_VERIFIED wood 141f35a3166d5e22d09e8340a9f8ef99ad9f8f1d3db9e20a657223bd804863e0
2026-12-04T17:37:42.2329092Z AUDIO_VERIFIED pickup 953b28b1e00d6d868618a6c1ec24caa200986b612a6ee39d8e591b3a27c8677a
2026-12-04T17:37:42.2330270Z AUDIO_VERIFIED shop 67f051bfae3c51db7aea70472b4898dc3d161466191e46ad4b4a12d661863a8c
2026-12-04T17:37:42.2331419Z AUDIO_VERIFIED toy 8ed8730ec867b010e3624c409033849e242cf29e039c8c60ecf444510f52b383
2026-12-04T17:37:42.2332737Z AUDIO_VERIFIED car_heavy 2f4a71ff6b3d67a20a59d326abfdb3fd80ea784d85137ca1b13c9009ca4506fc
2026-12-04T17:38:17.3761217Z TOYBOX_READY version=4.5.1-stable (official) web=false catalog=10 sim=3 audio=8 engine_setting=Jolt Physics
2026-12-04T17:38:18.3114104Z TOYBOX_TEST rig_import=true
2026-12-04T17:38:18.3114541Z TOYBOX_TEST audio_loaded=true
2026-12-04T17:38:18.3114933Z TOYBOX_TEST authored_catalog=true
2026-12-04T17:38:18.3115331Z TOYBOX_TEST finite_start=true
2026-12-04T17:38:18.3115727Z TOYBOX_RESULT pass=true failures=[]
2026-12-04T17:38:25.6099668Z 78fa53fc23ac196951094394a79bdd46b37c9d07e5a847cf90efb2abb8e7caab  ./Linux/stickman_toybox_06c.x86_64
2026-12-04T17:38:25.6102174Z bfdd939ea1c0035729614f27e46c730c71914a8c32a83ada9b8d4338be309cf0  ./Windows/stickman_toybox_06c.exe
2026-12-04T17:38:49.4173130Z FEEL_TEST parked_exit_no_damage True
2026-12-04T17:38:54.0444728Z FEEL_TEST idle_no_spin True
2026-12-04T17:38:55.3412614Z FEEL_TEST forward_straight True
2026-12-04T17:38:56.1512460Z FEEL_TEST turn_under_throttle True
2026-12-04T17:38:57.1302567Z FEEL_TEST braking True
2026-12-04T17:38:58.1193532Z FEEL_TEST reverse True
2026-12-04T17:38:59.2042584Z FEEL_TEST exit True
2026-12-04T17:38:59.2074678Z DRIVE_SAMPLES {"initial": {"pos": [7.0, 0.55, -6.0], "yaw": 0.0, "speed": 0.0, "hp": 100.0}, "idle": {"pos": [7.0, 0.55, -6.0], "yaw": 0.0, "speed": 0.0, "hp": 100.0}, "forward": {"pos": [6.913856, 0.55, -3.328843], "yaw": -0.06794884800911, "speed": 3.5633487701416, "hp": 100.0}, "turn": {"pos": [6.74013, 0.55, -1.558277], "yaw": -0.22026541829109, "speed": 1.07067966461182, "hp": 100.0}, "brake": {"pos": [6.714187, 0.55, -1.392921], "yaw": -0.24960240721703, "speed": 6.4489e-10, "hp": 100.0}, "reverse": {"pos": [7.110652, 0.55, -3.12353], "yaw": -0.19641821086407, "speed": -3.11900854110718, "hp": 100.0}}
2026-12-04T17:39:06.2940749Z FEEL_TEST collision_damage True
2026-12-04T17:39:06.2946076Z FEEL_TEST bumper_detach True
2026-12-04T17:39:06.2946859Z FEEL_TEST crash_fracture True
2026-12-04T17:39:08.2841913Z FEEL_TEST far_whiff True
2026-12-04T17:39:09.8198309Z FEEL_TEST light_contact True
2026-12-04T17:39:11.3949478Z FEEL_TEST heavy_same_rig_fall True
2026-12-04T17:39:13.8884320Z FEEL_TEST recovery True
2026-12-04T17:39:13.8885906Z FEEL_TEST retaliation True
2026-12-04T17:39:15.1220125Z FEEL_TEST reset True
2026-12-04T17:39:16.5479044Z TOYBOX_READY version=4.5.1-stable (official) web=false catalog=10 sim=3 audio=8 engine_setting=Jolt Physics
2026-12-04T17:39:16.5500015Z FEEL_ENTER pos=(7.0, 0.55, -6.0) heading=0.0
2026-12-04T17:39:16.5504900Z FEEL_EXIT side=1.0 pos=(9.0, 0.0, -6.0)
2026-12-04T17:39:16.5533280Z FEEL_ENTER pos=(7.0, 0.55, -6.0) heading=0.0
2026-12-04T17:39:16.5592195Z FEEL_EXIT side=1.0 pos=(9.185262, 0.0, -3.304739)
2026-12-04T17:39:16.5621063Z FEEL_ENTER pos=(7.0, 0.55, -6.0) heading=0.0
2026-12-04T17:39:16.5653195Z FEEL_BUMPER detached=true
2026-12-04T17:39:16.5653429Z TOYBOX_FRACTURE chunks=8
2026-12-04T17:39:16.5653756Z TOYBOX_CAR_DAMAGE hp=77 pre_speed=4.64994621276855 body=@StaticBody3D@290
2026-12-04T17:39:16.5690689Z FEEL_WHIFF tick=1335
2026-12-04T17:39:16.5701189Z TOYBOX_CONTACT player->toybox.brace hp=65 heavy=false sweep=true tick=1424 tip=(-0.44, 0.81, -0.930001)
2026-12-04T17:39:16.5707908Z TOYBOX_CONTACT toybox.brace->player hp=93
2026-12-04T17:39:16.5710399Z FEEL_FALL id=toybox.brace bodies=6 rig_visible=true
2026-12-04T17:39:16.5710893Z TOYBOX_CONTACT player->toybox.brace hp=36 heavy=true sweep=true tick=1493 tip=(-0.44, 0.81, -0.625841)
2026-12-04T17:39:16.5722293Z TOYBOX_RECOVERY id=toybox.brace hp=36 engaged=true same_rig=true
2026-12-04T17:39:16.5732599Z TOYBOX_CONTACT toybox.brace->player hp=81
2026-12-04T17:39:16.5745731Z FEEL_TEST no_script_errors True
2026-12-04T17:39:16.5745977Z FEEL_TEST no_shutdown_leak True
2026-12-04T17:39:16.5747358Z FEEL_CONTROL_RESULT {"parked_exit_no_damage": true, "idle_no_spin": true, "forward_straight": true, "turn_under_throttle": true, "braking": true, "reverse": true, "exit": true, "collision_damage": true, "bumper_detach": true, "crash_fracture": true, "far_whiff": true, "light_contact": true, "heavy_same_rig_fall": true, "recovery": true, "retaliation": true, "reset": true, "no_script_errors": true, "no_shutdown_leak": true}
2026-12-04T17:39:16.7159239Z 78fa53fc23ac196951094394a79bdd46b37c9d07e5a847cf90efb2abb8e7caab  ./Linux/stickman_toybox_06c.x86_64
2026-12-04T17:39:16.7161217Z bfdd939ea1c0035729614f27e46c730c71914a8c32a83ada9b8d4338be309cf0  ./Windows/stickman_toybox_06c.exe
```
