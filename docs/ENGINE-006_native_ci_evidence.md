# ENGINE-006 — Native feasibility evidence

CI workflow run [47366326092](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47366326092), job 145156982199, commit 9fbc9f275b425fac52a22a6b089bb5f1f1fc6961. Completed SUCCESS, 2026-12-04. Linux runner ubuntu-24.04. Original logs fetched through GitHub. This is a minimal probe, not a playable native Toybox game.

Official pinned editor and templates checked against upstream SHA512; imported actual ART-001 rig; project configured Jolt Physics; headless collision/finite probe passed, then same probe passed in actual exported Linux binary. Linux, Windows, Web export commands completed and hashed outputs. Windows and Web artifacts were not launched, web actual backend not confirmed, no GPU rendering, audio, input, save or gameplay parity tested in native probe. Setting logged rather than direct backend introspection. No binaries uploaded or public deployment, so export checksums document CI output only. Checkout action Node20 deprecation warning noted. Local environment still lacks Godot and cannot resolve download host.

## Exact selected log lines

```text
2026-12-04T15:34:38.3273430Z Godot_v4.5.1-stable_linux.x86_64.zip: OK
2026-12-04T15:34:45.3578851Z Godot_v4.5.1-stable_export_templates.tpz: OK
2026-12-04T15:35:10.5941593Z PROBE version=4.5.1-stable (official) engine_setting=Jolt Physics imported_rig=true web=false
2026-12-04T15:35:13.5833101Z PROBE_RESULT finite=true momentum_transfer=true target_peak_mps=2.97859883308411 imported_rig=true pass=true
2026-12-04T15:35:28.0577660Z PROBE version=4.5.1-stable (official) engine_setting=Jolt Physics imported_rig=true web=false
2026-12-04T15:35:28.0578611Z PROBE_RESULT finite=true momentum_transfer=true target_peak_mps=2.97859883308411 imported_rig=true pass=true
2026-12-04T15:35:28.0749868Z 82ba69bec6f6628e9ec995c3c5abd13566eadffe4468e20ba0ccda24e40481f1  ./Linux/export.log
2026-12-04T15:35:28.0750834Z 3cea1c1cca88a51f1329f7e04b02f289896b2945ca7441cbb344882e5ec8859c  ./Linux/toybox.x86_64
2026-12-04T15:35:28.0751460Z 82ba69bec6f6628e9ec995c3c5abd13566eadffe4468e20ba0ccda24e40481f1  ./Web/export.log
2026-12-04T15:35:28.0752130Z 9b374ecbc8558f480421e646f38aaa8a69d5b1d65ff7b48d0735da214c46773a  ./Web/index.apple-touch-icon.png
2026-12-04T15:35:28.0752878Z be33985bc7160d6bf9646f259cd86b259cd67b02ccb297ee5c44f8ac84327bc8  ./Web/index.audio.position.worklet.js
2026-12-04T15:35:28.0754149Z 5b476a9c9ce642c0ee4256436d1bc31d9c38f868aca0f9a8e2a57c18d2dec2a3  ./Web/index.audio.worklet.js
2026-12-04T15:35:28.0755235Z 6e974ab3d1941eeb6b8f4b9209c057a28a92b568472d4a93122c17f010cf173d  ./Web/index.html
2026-12-04T15:35:28.0756078Z 08808dd5397e9a502cb3624944151f87a9705b5b66b5c365c5ca4c6ab51525f5  ./Web/index.icon.png
2026-12-04T15:35:28.0756717Z 8a7c7d57f7da69bb71da9de302480b87e4c7ecb467ce643665b4a288683cd18f  ./Web/index.js
2026-12-04T15:35:28.0757284Z 11ade16650ddc2a27cb54e89b09f084fc6ef2158f6d4ef259e99ed771343dabd  ./Web/index.pck
2026-12-04T15:35:28.0757839Z 3cb4495c0b98dfbe4b663cbf2b6836473572339beb66d902367893162a70be0e  ./Web/index.png
2026-12-04T15:35:28.0758389Z 6498359ba889796a0d95a2f71113ac184badc0f2d84cf28f4103c7e399d2d547  ./Web/index.wasm
2026-12-04T15:35:28.0758967Z 82ba69bec6f6628e9ec995c3c5abd13566eadffe4468e20ba0ccda24e40481f1  ./Windows/export.log
2026-12-04T15:35:28.0759560Z ee0e626c9051ccc87a012f360eabb667a8f49ca7d4b281a36fb0c88cf72d6db4  ./Windows/toybox.exe
```

## Follow-up Web runtime test

Run [47366931853](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47366931853) at e2769c6df1230589d375492df2d25294f6d9f538: repeated native import/physics and all exports plus Linux executable smoke successfully, then failed in the browser test setup before launch because Python package `playwright==1.51.1` was unavailable. This is a harness failure, not a measured browser engine failure. Corrected pin to listed version 1.58.0 in commit 1a31c3fce37e795e72b690664cbe29d3ca8888b7; retry [47367181122](https://github.com/flyingdurian/stickman-vancouver/actions/runs/47367181122) started. Web launch remains unverified until completed evidence is read.

## Web retry outcome — verified success

Run 47367181122 at 1a31c3fce37e795e72b690664cbe29d3ca8888b7, job 145160033499, completed SUCCESS. Fetched actual logs: WebGL2 compatibility renderer; `PROBE version=4.5.1-stable (official) engine_setting=Jolt Physics imported_rig=true web=true`; actual Space input `PROBE_MANUAL_RESULT finite=true momentum_transfer=true target_peak_mps=2.97871947288513 imported_rig=true web=true pass=true`; `WEB_SMOKE_RESULT keyboard_contact=true imported_rig=true errors=0 renderer=software_WebGL_test`. Linux native peak 2.97859883308411 m/s. These validate the same minimal scene in both targets, not complete gameplay parity, actual backend introspection, hardware GPU performance or hosting. No public binaries distributed.
