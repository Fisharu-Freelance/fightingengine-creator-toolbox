# Project status

_Last updated: 31 December 2026_

## Release status

The Creator Toolbox QA4 automated release-candidate package is merged into `main` in PR #5. The merged package includes the new-game onboarding runbook, fresh-source import acceptance, QA4 release matrix, repository preflight, and simulator file-handle cleanup.

The following results were recorded for the QA4 merge (8e80c6d). They apply to that candidate only.

- QA4 repository preflight;
- strict `ResourceWarning` test run;
- Python compilation;
- whitespace checks;
- GitHub `Creator Toolbox checks`;
- GitHub `check-files`.

Post-split baseline run, 31 Dec 2026 (Windows 11, FightingEngine 0.1.0):

- **Static** — Python unit tests passed by folder: `07_test/tools` (37), `01_extract` (13), `07_test/unit` (3), `_shared/prototyper` (7), `characters/jessica` (4), and `import_tool` (6).
- **Simulator** — Training Dummy and Paul smoke runs found no changes (51 and 55 results, respectively). The full regression completed with only the two unaccepted Alice additions described below. `q1.py` found no changes in the air throw, Paul throw rule, or Training Dummy drill traces.
- **Editor** and **Clean-machine** — not run.

## Open acceptance boundary

QA4 is not a claim that every manual release gate has passed. These require a human with the appropriate local access:

- a fresh Windows user, machine, or clean snapshot;
- a fresh legally owned source set for a game not already scanned;
- extraction, normalization, blueprint/spec, generation, and editor validation;
- clean deletion and rebuild from retained source/spec inputs;
- provenance and license evidence;
- editor screenshots or video for behavior that CI and the simulator cannot prove.

Until those records exist, report the project as **automated RC passed; manual QA4 acceptance pending**.

## Branch policy

The public branch model is `testers` → `main`. Public pull requests go to `testers`; `main` takes changes only by pull request with the owner's approval. See [`WORKFLOW.md`](../WORKFLOW.md).

## Current work

The detailed task tracker is [`TICKETS.md`](TICKETS.md). The overall release gate remains closing manual Creator Toolbox acceptance gaps without publishing private game data or claiming simulator-only results as editor confirmation. The next focused work session is the Tekken 8 mechanics audit below.

The next focused work session should start fresh on the Tekken 8 system-mechanics audit, not continue Paul's unresolved implementation attempts. The current review snapshot is [`audits/tekken8_system_mechanics_handoff.md`](audits/tekken8_system_mechanics_handoff.md). `games/tekken8/system_mechanics.md` contains substantial mechanics notes but its overview, source inventory, coverage claims and some rows are stale or overstate verification; treat it as a lead list, not a complete audit. No Wavu pages have been archived through Chrome during the interrupted session. Begin by using Chrome's **Save page as → Single page** for the Mechanics-linked pages and relevant subpages, keeping those local references outside the public checkout unless their redistribution rights are confirmed. Then audit against those saved sources, current Tekken game data and FightingEngine's manual, and update the status ledger before implementing anything.

The `dev` branch now includes the read-only no-AI import planner, machine-readable route cards, offline tool doctor, local provenance manifest helper, and no-AI/low-AI user guide. These are automated/documentation gates; they do not replace a fresh-source extraction run or editor validation.

## Engine version baseline (checked 31 December 2026)

The documented and locally installed development baseline is FightingEngine 0.1.0. The official download page still advertises 0.1.0, released 25 December 2026, and the official manual identifies itself as the 0.1.0 manual. No newer official release or mandatory upgrade requirement was found in the official sources checked on 31 December 2026. Continue development on 0.1.0; re-evaluate compatibility and regression evidence when an official newer release is published. This is a checked-current-source finding, not a promise of future compatibility. Sources: [official download/release history](https://fightingengine.com/download.html), [official manual](https://fightingengine.com/docs/index.html), [install/update instructions](https://fightingengine.com/docs/install.html).

The first parallel Virtua Fighter 4 Evolution character batch is now integrated: Wolf, Aoi, and Lei-Fei each have a character-local thin-slice package and explicit editor/source checklist. None is playable yet because the MRG decoder, weighted models, skeletons, animation clips, and verified move data remain unavailable. Shared VF4 extraction and mechanics work stays serialized.

Game Blueprint coverage now also includes explicit unknown route cards for Street Fighter III: 3rd Strike and Street Fighter IV. Their missing rig/export and move-data evidence is recorded as a blocker rather than implied support.

CT-001 now has a deterministic `pipeline prototype jessica check` command that validates saved picks against the active clip index. The remaining prototype gate is conversion into a recipe, move table, compatible motions, and skeleton, followed by editor validation.

CT-003 and CT-004 now have deterministic drill/throw/kick checks and a documented 11-drill editor checklist. They remain open until the required hands-on editor validation is recorded.

CT-012 now includes two deterministic Alice combo replay cases with exact editor checks, plus corrected Terry combo labels. On 31 Dec 2026 the full regression completed in 52 minutes 25 seconds with a 3-engine concurrency limit and no memory refusal. It exited 1 because it added exactly those two Alice combo rows against the historical baseline. This is Simulator evidence only; the rows were not accepted, and CT-005 remains blocked until the owner checks both combos in the editor and accepts the rows.

CT-001/CT-008 prototype validation now rejects inconsistent source timing and invalid damage, reports missing motion/skeleton/geometry/input handoff data, and flags required retiming. Jessica recipe conversion remains blocked; no source facts or editor results were invented.

QA4 now has a private evidence worksheet covering all 17 fresh-install runbook rows and the release-matrix entries, linked from the runbook. It distinguishes automated output from human observations and keeps manual, editor, clean-machine, fresh-source, rebuild, and legal gates at `NOT RUN` until evidence exists.

CT-007 now has eight individually recordable Alice editor checks for normal and command throw breaks, including wrong-input and no-input baselines in both facing directions. The checklist is prepared; human editor observations remain pending.

CT-006 now documents KOF Maximum Impact and Bloody Roar Extreme throw-break rules separately from engine settings, with boundary probes and editor checks. Effective windows, throw range, invulnerability, and timeout behavior remain runtime/editor questions.

CT-009/CT-010 now have deterministic Jessica asset-ledger checks that distinguish missing, pending, rejected, duplicate, and reviewed records for movement and audio independently. The validator passes its structural cases, but all 9 movement and 12 audio records still require genuine source and rights evidence; no media or licensing claims were added.

CT-011 now rejects non-finite logo coordinates and non-positive logo dimensions, with deterministic tests and a handoff checklist for asset provenance, build validation, and editor acceptance. No finished theme assets or licensing evidence are present, and editor verification remains pending.

CT-017 now has a synthetic nested ISO/CVM inventory regression and an explicit MRG feasibility checklist. The repository still lacks a verified MRG member layout and MRG_GZ compression specification; no decoder assumptions or fighter-playability claims were added.

CT-012 now records 15 repeatable two-play simulator cases across Paul, Donald, Zaki, and Powered Akira. Candidate routes that dropped hits were excluded. These are simulator results only; editor confirmation and full regression remain pending.

CT-002/CT-013 now has a repository preflight validator for the blank public QA4 worksheet. It checks all 17 ordered rows, matrix mappings, required columns, stop conditions, empty result IDs, and `NOT RUN` defaults. The validator establishes worksheet integrity only; manual, editor, clean-machine, and legal gates remain not run.

CT-001/CT-008 now has a read-only `python pipeline.py prototype jessica handoff` check. It fails closed when format 1 lacks motion files, a compatible skeleton, hit geometry/active windows, target inputs, or source fields. Jessica remains blocked for recipe generation and editor playability; no source data was invented.

CT-006 now includes a blocked Tekken 7/Steve route card and regression coverage. The repository has no verified Tekken 7 platform/release/source format or reader, so the route has zero extraction steps and explicit stop conditions rather than invented commands.

CT-003/CT-004 now validates all 11 Training Dummy editor checklist rows against the free drill manifest and rejects missing/duplicate/misnamed rows, wrong numbering, blank instructions, or missing result cells. The check is deterministic preparation only; editor verification remains outstanding. The first-party `TestCage` test fixture is now tracked at `07_test/stages/TestCage/` for the default simulator stage path; its bundle validator passes, but editor verification remains outstanding and it does not establish a complete regression inventory.

CT-006 now also has explicit blocked route cards for Tekken 3 and Virtua Fighter 5. Both routes accept no source input and have no extraction steps because their reader/format evidence is missing; route coverage tests enforce that they remain visibly blocked.

CT-012 now has an offline consistency test for all 15 recorded mirror entries across Paul, Donald, Zaki, and Powered Akira. It verifies each route reference, input string, positive minimum hit count, finite damage, and recorded hit minimum. It does not independently prove simulator replay or editor behavior.

CT-007 now has an offline validator for HTML checklist row identities, required fields, saved evidence states, and explicit unverified output. Paul’s undisplayed `AA1` row was corrected by moving it into the rendered section. The duplicate `O9` remains unresolved because repository history provides no authoritative replacement identifier; the other five checklists pass structural validation. Editor testing remains `NOT RUN`.

CT-006’s full indexed-route audit found no missing route cards: all 13 indexed games have route cards and guide references. A deterministic test now enforces that every unknown route has zero extraction steps, an explicit stop condition, and blocked CLI output. The cards classify five routes as `unknown`, four as `partial` and four as `verified`. See the [route coverage audit](audits/ct006_route_coverage.md).

CT-009/CT-010 now reject placeholder provenance values such as `N/A`, `pending`, and `-`, with offline tests for missing records, unresolved statuses, and incomplete evidence. Jessica still has 9 motion slots and 12 audio slots without reviewed records; no rights or licenses were claimed. CT-010 now links to an audio review handoff and candidate table, but every audio slot still requires first-party source and rights review.
