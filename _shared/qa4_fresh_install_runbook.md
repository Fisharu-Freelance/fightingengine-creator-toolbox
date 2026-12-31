# QA4 release-candidate runbook: fresh install and fresh assets

QA4 is the release-candidate test for a person starting on a new Windows machine. Its primary question is whether the Creator Toolbox can take a clean checkout and a fresh, legally owned asset set through the documented pipeline without hidden files, stale generated projects, or an AI assistant repairing the workflow.

This document is a test procedure, not a claim that any gate has passed.

## Rules

- Use a new Windows user account or a clean machine snapshot.
- Start with a fresh clone and one fresh asset set that the tester is authorized to inspect and extract.
- Keep game files, extracted files, models, sounds, credentials, decryption material, and generated FightingEngine projects outside the repository and out of the evidence archive.
- Do not use a second checkout, prior results, hidden helper scripts, or an AI assistant during the no-AI pass.
- Record exact versions, paths, commands, exit codes, screenshots, and the first incorrect output.
- Delete generated projects before a rebuild. A passing simulator run never closes an editor or clean-machine gate.

## Prerequisites to record

| Item | Record |
|---|---|
| Windows build and fresh-user/snapshot identifier | |
| FightingEngine version and install path | |
| Blender version and add-on version | |
| Python version available as `python` on PATH | |
| Git version and checkout path | |
| Repository commit under test | |
| Source game/release and legal ownership basis | |
| Free disk space and RAM | |
| Whether the test is no-AI or assisted | |

## Run sheet

Copy the [CT-002 / CT-013 evidence worksheet](../07_test/qa/CT-013.md) outside the checkout for each attempt. It maps these row numbers to the release matrix and separates command output from human observations.

**Row 3 blocker.** `07_test/tools/check_system.py` requires `Projects\Paul\character.fedef` and saves timing settings after measurement. Record a missing project or settings change and stop under the worksheet rules. Never preload a prior project or substitute an unmeasured plan to pass this gate.

Record QA4-16 (original fighter) and QA4-19 (owner decision) separately in the worksheet.

Run from the repository root in PowerShell. Save terminal output under an external evidence folder, never under the repository.

| # | Gate | Command/action | Hard pass condition | Evidence |
|---|---|---|---|---|
| 1 | Fresh checkout | `git clone <approved-url>`; `cd` into the clone; `git status --short` | Checkout has no generated projects, raw assets, credentials, or prior results | clone log and clean status |
| 2 | Tool preflight | `.\pipeline` | Required programs are listed with actionable missing-tool messages; no hidden configuration is required | terminal capture |
| 3 | PC plan | `.\pipeline system --measure` | Prints an engine/test plan without applying settings or modifying source files | before/after file list and output |
| 4 | Repository preflight | `python 07_test/tools/qa4_preflight.py` | Repository-side prerequisites pass; manual and editor gates are explicitly reported as pending | report |
| 5 | No-assets baseline | `.\pipeline dummy` | Training Dummy is generated from tracked/sample inputs only and opens in the editor | build log and editor capture |
| 6 | Fresh source intake | Follow `_shared/qa4_creator_toolbox_import.md` for one authorized source | Source is recorded locally; no proprietary file enters Git or evidence archive | provenance record and manifest path outside repo |
| 7 | New-game entry | Create/review `games/<game>/game.md`; record source format, platform/release, tools, outputs, rules, controls, unknowns, and local-only boundaries | A new user can understand the game route without borrowing another game's undocumented assumptions | game guide review |
| 8 | New-game extraction route | Create/review `games/<game>/EXTRACT.md` or the equivalent game guide; mark any unverified command `TODO` | Extractor, raw output, manifest, and missing-data behavior are explicit; no invented command is used | guide + command log |
| 9 | New-game format and blueprint | Record reader/format notes and check `_shared/game_blueprints.md` coverage | Controls, rules, move data, source mapping, tests, and explicit unknowns are covered before character generation | blueprint review |
| 10 | Extract | Follow the new-game guide; run only its named extractor and `python 01_extract/build_manifest.py <raw-folder>` when documented | Required source files are present or the manifest names each missing item; the game's folder is untouched | command log and local manifest |
| 11 | Normalize | Run the new game's documented normalizer; inspect model, first clips, textures, and audio locally | Outputs satisfy Stage 2's check and remain outside the repository | local output inventory and inspection notes |
| 12 | Spec | Run the new game's documented spec builder; verify source links and null unknowns | Every included move has a source, clip, startup, and level, or an explicit unresolved note | spec review |
| 13 | Generate | Run the character's documented `model`, `rig`, `import`, and `build` steps; close the editor before import | Build ends with `errors: 0`; generated project is outside the repository and contains no hidden dependency | build log and project inventory |
| 14 | Editor import | Open the generated project in FightingEngine | Editor validation and move-link checks pass; idle, walk, jab, launcher, and one special can be played | screenshots/video and checklist |
| 15 | Clean rebuild | Delete the generated project; rebuild from the repository plus the locally retained source/spec inputs | Rebuild is reproducible and does not depend on stale generated files | deletion log and second build log |
| 16 | Test package | Run the relevant simulator/regression checks, then `.\pipeline checklist` | Automated output is labeled simulator-only; editor results are recorded separately | command output and saved checklist |
| 17 | Submission safety | Preview `.\pipeline submit changes "QA4 review"` without `--send` (fetches `main`). Compare the list with intended changes and inspect contents and redactions by hand | Report contains no game files, engine files, credentials, or personal data | dry-run output |

## Failure handling

Stop at the first failed hard gate. Record the command, first incorrect output, expected output, environment, and smallest proposed repair. Reset to the clean snapshot and repeat after a repair. Do not edit the guide during the failed run and then call the same run a pass.

## New-game rule

The first character from an unscanned game is also a toolbox-extension test. Do not start character generation until the game entry, extraction route, format notes, blueprint coverage, source mapping, and unknowns are documented. A game-specific command that has not been verified on the fresh source must be marked `TODO`, not presented as a working route.

## Ticket mapping

- CT-002: clean-machine/no-AI acceptance run.
- CT-003 and CT-004: Training Dummy editor validation and drills.
- CT-006: Game Blueprint completeness for the selected source game.
- CT-007: editor checklist and evidence package.
- CT-008: no-assets/original-fighter build path where selected.
- CT-009 and CT-010: legal movement and sound provenance.
- CT-013: QA4 release-candidate campaign and this runbook.
