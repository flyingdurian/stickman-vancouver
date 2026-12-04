# STICKMAN: VANCOUVER — Production kit 0.3
Creative Director: project owner. Lead integration: AI development chat.
This repository seed is not yet synchronized with GitHub. Build 0.2 is an offline software-rendered browser lab, not the production engine or acceptance build.

## Start here
- `docs/PRODUCT.md`: creative mandate and first-experience acceptance criteria.
- `AGENTS.md`: mandatory coordination and ownership rules.
- `contracts/asset_requests.json`: canonical work order list (requested, not delivered).
- `contracts/interfaces.md`: engine-neutral coordinates, rig, events and audio contracts.
- `handoffs/ART-001.md`, `AUDIO-001.md`, `SIM-001.md`, `QA-001.md`: copy into dedicated AI chats, with the kit or repository access.
- `contracts/delivery.example.json`: submission metadata example; replace example data before submission.
- `builds/stickman_sandbox_02.html`: current playable lab. Desktop Chrome/Edge; open locally, or serve with a local static server. H phone; J punch, K kick, L dodge, E interact, F talk; P save, O load; WASD move, Shift run, Q/R rotate. Audio starts after Enter city.
- `docs/smoke-test.txt`: limited automated checks; direct navigation blocked in test environment, tested with injected HTML and a mocked localStorage.

## Repository setup (one-time owner action)
Create a **private** repository `stickman-vancouver` on GitHub, upload this extracted kit to its default branch, and authorize access for the GitHub integration. Do not publish licensed or private assets. Share the repository URL with the lead and every worker chat. For uploads of binary assets use an authorized Git client or GitHub web UI; a text-only connector is not sufficient. Workers without repo write access return a ZIP and delivery metadata for integration. Do not create competing repositories.

## Work cycle
Read main + current task contract, branch from main, implement only assigned IDs, validate, submit PR or ZIP plus delivery manifest, lead reviews and integrates. Only the creative director accepts the build. No agent marks features approved on its own. Avoid merging unrelated tasks.
