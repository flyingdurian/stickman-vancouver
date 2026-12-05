# ENGINE-009 final candidate evidence

Source 4c2fa90cd9dfe149a0554183307b19790b6b1b1c. [CI run 47394419853](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47394419853), job 145256009686, SUCCESS. Full design and preceding failures docs/ENGINE-009.md. CI source smoke 4/4 and recovered exact Linux smoke 4/4; no script or resource leak warning in these runs. Native exported Linux graphical keyboard controls 21/21; actual no state injection. Real eight pin falls, actual contact, light/heavy, miss and recovery/retaliation. Parked entry/exit HP100; actual crash to 77% with bumper/eight chunks, brake/exit confirmed by distinct FEEL_EXIT side=1 pos=(8.021885,0,3.878145); no further damage event. This is a limited specific pass, not proof root cause solved. Three earlier revisions also passed this sequence. Audio loaded four additional Ogg sources, sampled internal bus peak -10.8967 dBFS in final run; 34 foot starts/3 motor starts, Dummy driver (no audible playback confirmation). No graphical shutdown leak warning; earlier audio-enabled smoke leak fixed by suppressing ambience playback in smoke only; intermittent leak not universally resolved. Seven ART-005A clip IDs sampled, get-up not used. Software graphical engine FPS samples n=83 min1 median19 max22, not hardware benchmark, includes startup/reset/menu/trace. No independent Windows execution, no physical audio listening, no long soak, no creative acceptance. Prior loot/shop systems retained but not fully retested. CI harness post-crash exit predicate uses earlier exit count as well, independently inspected actual third FEEL_EXIT and single damage event in full logs. No Web build. No new assignment beyond targeted QA.

## Delivery
Encrypted CI artifact 15872312867 SHA256 7fb18c6ec4b12925e086fad50a2a9d309f15bfdf0dd4a2d9669bc28993db47b0; plaintext recovered archive SHA256 b1de8aa40b20a85595d205316f96b652d4bec120e08e9dd669a749284845c3a2. All 121 included files verified against exact manifest, ZIP CRC passed. No plaintext public artifact. Three private Library files under /STICKMAN VANCOUVER Builds:
- STICKMAN_VANCOUVER_Rainline_01_Windows.zip 34,421,944 bytes SHA256 0646e1e9634ba95df62f0523903643f85ee0ceee5bc5723cc54f3311be6b5dca, exact Windows executable SHA256 67a48ad85fc03b20980d71ee61839236fd20356a9564c9b21162bccf2df93b1b. Unsigned x64, exported only, no editor.
- STICKMAN_VANCOUVER_Rainline_01_QA_INTERNAL.zip 33,313,806 bytes SHA256 1d7f94d8508b991fd83f5120181f2c6b3fa76ca3b5cde9170882153432f92572; exact Linux executable SHA256 62302b287e38af9d8e039b341623b99abaa0fc612d26eaf509331129f23ed809, original CI logs/screenshots, 107 timestamped JPEG frames, frame-times.json, SHA256SUMS, verification and local smoke. Windows executable separately in director ZIP.
- Rainline_Yard_01_Gameplay_Captures.mp4 3,287,421 bytes SHA256 96e639ae171f05244ac559b0ee841c0dee07d3dd0e15fbfd44cc143dbef8a730. 53.5s continuous sampled capture sequence (2 fps, 107 actual CI gameplay screenshots; actual timestamps 0–53.666s; constant-rate conversion, not full-frame motion capture or audio). Captures include launch/menu/reset, successful bowling, normal driving, crash, intentional whiff, light/heavy and recovery, no gameplay mockups. Full-speed recording attempt blocked by streaming exec capability, no claim of full-rate footage.

## Disposition
Meaningful experimental progress: actual authored motions, a cohesive activity layout and real chain reaction. Still basic low-poly art, no proof engaging or acceptable. Offer optional director Windows checkpoint only after showing evidence, no pressure to repeat full playtest. HOLD. Main unchanged. QA independent retest P0 crash exit and new motion and chain mechanics required.

## Selected exact log lines
```text
2026-12-04T18:08:06.8527333Z MOTION_VERIFIED ef49f676ff6c691228596c232888d7384b39f8c1ae08dc7286d6e65b5be6792a
2026-12-04T18:08:06.8527793Z YARD_AUDIO_VERIFIED step1.ogg d31a5d7c3b63b0faa3e9ec4e3fe29b45877b7f74a74495c14a1a1c3d91d79e37
2026-12-04T18:08:06.8528307Z YARD_AUDIO_VERIFIED step2.ogg 42ef39aaa051e392afc1778df235cabc31c8664217fc572107cc0055781a95af
2026-12-04T18:08:06.8528796Z YARD_AUDIO_VERIFIED motor.ogg 0d1ec7454b59b1e77ed5fbb5164ccbeb00b1a4b35c3e469600cb43c9bd9e9b45
2026-12-04T18:08:06.8529548Z YARD_AUDIO_VERIFIED harbour.ogg 2cb6c0c8f5fb85fc5a13a1cd9043921cbaf27413e6f360aae4c1868ed1e95a99
2026-12-04T18:08:40.2638629Z YARD_AUDIO loaded=4 ambience=false
2026-12-04T18:08:40.2639232Z YARD_READY stage=rainline_v1 motion=ART-005A
2026-12-04T18:08:41.1680558Z TOYBOX_RESULT pass=true failures=[]
2026-12-04T18:08:47.5515610Z 62302b287e38af9d8e039b341623b99abaa0fc612d26eaf509331129f23ed809  ./Linux/stickman_rainline_01.x86_64
2026-12-04T18:08:47.5517046Z 67a48ad85fc03b20980d71ee61839236fd20356a9564c9b21162bccf2df93b1b  ./Windows/stickman_rainline_01.exe
2026-12-04T18:09:38.8368257Z FEEL_TEST ball_launch True
2026-12-04T18:09:42.8641077Z FEEL_TEST real_pin_chain True
2026-12-04T18:09:47.4214030Z FEEL_TEST parked_exit_no_damage True
2026-12-04T18:09:52.0690853Z FEEL_TEST idle_no_spin True
2026-12-04T18:09:53.4033660Z FEEL_TEST forward_straight True
2026-12-04T18:09:54.1710344Z FEEL_TEST turn_under_throttle True
2026-12-04T18:09:55.1681954Z FEEL_TEST braking True
2026-12-04T18:09:56.1440823Z FEEL_TEST reverse True
2026-12-04T18:09:57.2270566Z FEEL_TEST exit True
2026-12-04T18:09:57.2281616Z DRIVE_SAMPLES {"initial": {"pos": [7.0, 0.55, -6.0], "yaw": 0.0, "speed": 0.0, "hp": 100.0}, "idle": {"pos": [7.0, 0.55, -6.0], "yaw": 0.0, "speed": 0.0, "hp": 100.0}, "forward": {"pos": [6.906429, 0.55, -3.209098], "yaw": -0.07018296420574, "speed": 3.61092042922974, "hp": 100.0}, "turn": {"pos": [6.499669, 0.55, -0.17068], "yaw": -0.29089692234993, "speed": 4.2014627456665, "hp": 100.0}, "brake": {"pos": [6.295328, 0.55, 0.599288], "yaw": -0.37618952989578, "speed": 2.0246219e-07, "hp": 100.0}, "reverse": {"pos": [6.87449, 0.55, -0.969979], "yaw": -0.33214089274406, "speed": -3.05537509918213, "hp": 100.0}}
2026-12-04T18:10:04.2369358Z FEEL_TEST collision_damage True
2026-12-04T18:10:04.2369899Z FEEL_TEST bumper_detach True
2026-12-04T18:10:04.2370641Z FEEL_TEST crash_fracture True
2026-12-04T18:10:08.3376343Z FEEL_TEST post_crash_exit_no_secondary_damage True
2026-12-04T18:10:10.2250399Z FEEL_TEST far_whiff True
2026-12-04T18:10:11.7602846Z FEEL_TEST light_contact True
2026-12-04T18:10:13.3743422Z FEEL_TEST heavy_same_rig_fall True
2026-12-04T18:10:15.8302921Z FEEL_TEST recovery True
2026-12-04T18:10:15.8303808Z FEEL_TEST retaliation True
2026-12-04T18:10:17.1278723Z FEEL_TEST reset True
2026-12-04T18:10:19.2619490Z YARD_AUDIO loaded=4 ambience=true
2026-12-04T18:10:19.2619903Z YARD_READY stage=rainline_v1 motion=ART-005A
2026-12-04T18:10:19.2647553Z YARD_LAUNCH heavy=true ball=(-6.0, 0.55, -2.1) impulse=30
2026-12-04T18:10:19.2652900Z YARD_AUDIO_MIX peak_db=-12.1815462112427 steps=6 motor_starts=0 driver=Dummy
2026-12-04T18:10:19.2653436Z YARD_MOTION { "ready_loose": 408, "run": 99, "heavy_swing": 67 }
2026-12-04T18:10:19.2663518Z YARD_CHAIN pins=1 tick=215 ball_pos=(-6.126119, 0.549926, 2.22813)
2026-12-04T18:10:19.2666197Z YARD_CHAIN pins=2 tick=225 ball_pos=(-6.132662, 0.549981, 2.535251)
2026-12-04T18:10:19.2669305Z YARD_CHAIN pins=4 tick=235 ball_pos=(-6.129993, 0.550011, 2.799444)
2026-12-04T18:10:19.2670021Z YARD_CHAIN pins=5 tick=236 ball_pos=(-6.128998, 0.550017, 2.823548)
2026-12-04T18:10:19.2673395Z YARD_CHAIN pins=6 tick=249 ball_pos=(-6.11602, 0.550006, 3.103418)
2026-12-04T18:10:19.2674324Z YARD_CHAIN pins=7 tick=251 ball_pos=(-6.113637, 0.550004, 3.14299)
2026-12-04T18:10:19.2682917Z YARD_CHAIN pins=8 tick=283 ball_pos=(-6.100905, 0.550004, 3.694533)
2026-12-04T18:10:19.2695860Z YARD_AUDIO_MIX peak_db=-17.5375385284424 steps=6 motor_starts=0 driver=Dummy
2026-12-04T18:10:19.2696397Z YARD_MOTION { "ready_loose": 944, "run": 99, "heavy_swing": 75 }
2026-12-04T18:10:19.2731268Z YARD_AUDIO_MIX peak_db=-26.765380859375 steps=7 motor_starts=0 driver=Dummy
2026-12-04T18:10:19.2731928Z YARD_MOTION { "ready_loose": 1468, "run": 115, "heavy_swing": 75 }
2026-12-04T18:10:19.2754318Z FEEL_EXIT side=1.0 pos=(9.0, 0.0, -6.0)
2026-12-04T18:10:19.2763165Z YARD_AUDIO_MIX peak_db=-18.2317924499512 steps=14 motor_starts=1 driver=Dummy
2026-12-04T18:10:19.2763714Z YARD_MOTION { "ready_loose": 1888, "run": 198, "heavy_swing": 75 }
2026-12-04T18:10:19.2793379Z YARD_AUDIO_MIX peak_db=-21.9654769897461 steps=21 motor_starts=1 driver=Dummy
2026-12-04T18:10:19.2794002Z YARD_MOTION { "ready_loose": 2329, "run": 297, "heavy_swing": 75 }
2026-12-04T18:10:19.2827140Z YARD_AUDIO_MIX peak_db=-20.4180202484131 steps=21 motor_starts=2 driver=Dummy
2026-12-04T18:10:19.2827568Z YARD_MOTION { "ready_loose": 2698, "run": 297, "heavy_swing": 75 }
2026-12-04T18:10:19.2857930Z YARD_AUDIO_MIX peak_db=-19.2643890380859 steps=21 motor_starts=2 driver=Dummy
2026-12-04T18:10:19.2858299Z YARD_MOTION { "ready_loose": 3058, "run": 297, "heavy_swing": 75 }
2026-12-04T18:10:19.2861408Z FEEL_EXIT side=1.0 pos=(8.92748, 0.0, -0.79861)
2026-12-04T18:10:19.2880125Z YARD_AUDIO_MIX peak_db=-21.7356929779053 steps=27 motor_starts=2 driver=Dummy
2026-12-04T18:10:19.2880518Z YARD_MOTION { "ready_loose": 3512, "run": 362, "heavy_swing": 75 }
2026-12-04T18:10:19.2904950Z YARD_AUDIO_MIX peak_db=-20.1359672546387 steps=29 motor_starts=3 driver=Dummy
2026-12-04T18:10:19.2905325Z YARD_MOTION { "ready_loose": 3886, "run": 399, "heavy_swing": 75 }
2026-12-04T18:10:19.2915352Z TOYBOX_CAR_DAMAGE hp=77 pre_speed=4.64994621276855 body=@StaticBody3D@1829
2026-12-04T18:10:19.2932193Z YARD_AUDIO_MIX peak_db=-11.3769683837891 steps=29 motor_starts=3 driver=Dummy
2026-12-04T18:10:19.2932563Z YARD_MOTION { "ready_loose": 4246, "run": 399, "heavy_swing": 75 }
2026-12-04T18:10:19.2939825Z FEEL_EXIT side=1.0 pos=(8.021885, 0.0, 3.878145)
2026-12-04T18:10:19.2954290Z YARD_AUDIO_MIX peak_db=-22.9166011810303 steps=31 motor_starts=3 driver=Dummy
2026-12-04T18:10:19.2954682Z YARD_MOTION { "ready_loose": 4731, "run": 399, "heavy_swing": 75 }
2026-12-04T18:10:19.2974134Z TOYBOX_CONTACT player->toybox.brace hp=65 heavy=false sweep=true tick=2156 tip=(-0.379736, 1.07808, -0.595584)
2026-12-04T18:10:19.2975614Z YARD_AUDIO_MIX peak_db=-19.5344295501709 steps=33 motor_starts=3 driver=Dummy
2026-12-04T18:10:19.2976125Z YARD_MOTION { "ready_loose": 5188, "run": 443, "heavy_swing": 75, "light_swing": 70, "stagger": 5 }
2026-12-04T18:10:19.2981320Z TOYBOX_CONTACT toybox.brace->player hp=93
2026-12-04T18:10:19.2984365Z FEEL_FALL id=toybox.brace bodies=6 rig_visible=true
2026-12-04T18:10:19.2984788Z TOYBOX_CONTACT player->toybox.brace hp=36 heavy=true sweep=true tick=2230 tip=(-0.335417, 1.380487, -0.175675)
2026-12-04T18:10:19.2995291Z TOYBOX_RECOVERY id=toybox.brace hp=36 engaged=true same_rig=true
2026-12-04T18:10:19.2997850Z YARD_AUDIO_MIX peak_db=-10.8966846466064 steps=34 motor_starts=3 driver=Dummy
2026-12-04T18:10:19.2998438Z YARD_MOTION { "ready_loose": 5467, "run": 465, "heavy_swing": 150, "light_swing": 118, "stagger": 22, "ready_guard": 39, "walk": 14 }
2026-12-04T18:10:19.3004946Z TOYBOX_CONTACT toybox.brace->player hp=81
2026-12-04T18:10:19.3017977Z FEEL_TEST no_script_errors True
2026-12-04T18:10:19.3018243Z FEEL_TEST no_shutdown_leak True
2026-12-04T18:10:19.3019495Z FEEL_CONTROL_RESULT {"ball_launch": true, "real_pin_chain": true, "parked_exit_no_damage": true, "idle_no_spin": true, "forward_straight": true, "turn_under_throttle": true, "braking": true, "reverse": true, "exit": true, "collision_damage": true, "bumper_detach": true, "crash_fracture": true, "post_crash_exit_no_secondary_damage": true, "far_whiff": true, "light_contact": true, "heavy_same_rig_fall": true, "recovery": true, "retaliation": true, "reset": true, "no_script_errors": true, "no_shutdown_leak": true}
2026-12-04T18:10:19.4293576Z 62302b287e38af9d8e039b341623b99abaa0fc612d26eaf509331129f23ed809  ./Linux/stickman_rainline_01.x86_64
2026-12-04T18:10:19.4294732Z 67a48ad85fc03b20980d71ee61839236fd20356a9564c9b21162bccf2df93b1b  ./Windows/stickman_rainline_01.exe
```
