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
| Git version and checkout path | |
| Repository commit under test | |
| Source game/release and legal ownership basis | |
| Free disk space and RAM | |
| Whether the test is no-AI or assisted | |

## Run sheet

Run from the repository root in PowerShell. Save terminal output under an external evidence folder, never under the repository.

| # | Gate | Command/action | Hard pass condition | Evidence |
|---|---|---|---|---|
| 1 | Fresh checkout | `git clone <approved-url>`; `cd` into the clone; `git status --short` | Checkout has no generated projects, raw assets, credentials, or prior results | clone log and clean status |
| 2 | Tool preflight | `.\pipeline` | Required programs are listed with actionable missing-tool messages; no hidden configuration is required | terminal capture |
| 3 | PC plan | `.\pipeline system --measure` | Prints an engine/test plan without applying settings or modifying source files | before/after file list and output |
| 4 | Repository preflight | `python 07_test/tools/qa4_preflight.py` | Repository-side prerequisites pass; manual and editor gates are explicitly reported as pending | report |
| 5 | No-assets baseline | `.\pipeline dummy` | Training Dummy is generated from tracked/sample inputs only and opens in the editor | build log and editor capture |
| 6 | Fresh source intake | Follow `_shared/qa4_creator_toolbox_import.md` for one authorized source | Source is recorded locally; no proprietary file enters Git or evidence archive | provenance record and manifest path outside repo |
| 7 | Extract | Follow the selected `games/<game>/EXTRACT.md` or `game.md`; run the named extractor and `python 01_extract/build_manifest.py <raw-folder>` | Required source files are present or the manifest names each missing item; the game's folder is untouched | command log and local manifest |
| 8 | Normalize | Run the selected game's documented normalizer; inspect model, first clips, textures, and audio locally | Outputs satisfy Stage 2's check and remain outside the repository | local output inventory and inspection notes |
| 9 | Spec | Run the selected game's documented spec builder; verify source links and null unknowns | Every included move has a source, clip, startup, and level, or an explicit unresolved note | spec review |
| 10 | Generate | Run the character's documented `model`, `rig`, `import`, and `build` steps; close the editor before import | Build ends with `errors: 0`; generated project is outside the repository and contains no hidden dependency | build log and project inventory |
| 11 | Editor import | Open the generated project in FightingEngine | Editor validation and move-link checks pass; idle, walk, jab, launcher, and one special can be played | screenshots/video and checklist |
| 12 | Clean rebuild | Delete the generated project; rebuild from the repository plus the locally retained source/spec inputs | Rebuild is reproducible and does not depend on stale generated files | deletion log and second build log |
| 13 | Test package | Run the relevant simulator/regression checks, then `.\pipeline checklist` | Automated output is labeled simulator-only; editor results are recorded separately | command output and saved checklist |
| 14 | Submission safety | Run the repository submission check or `.\pipeline submit` without `--send` | Report contains no game files, engine files, credentials, or personal data | dry-run output |

## Failure handling

Stop at the first failed hard gate. Record the command, first incorrect output, expected output, environment, and smallest proposed repair. Reset to the clean snapshot and repeat after a repair. Do not edit the guide during the failed run and then call the same run a pass.

## Ticket mapping

- CT-002: clean-machine/no-AI acceptance run.
- CT-003 and CT-004: Training Dummy editor validation and drills.
- CT-006: Game Blueprint completeness for the selected source game.
- CT-007: editor checklist and evidence package.
- CT-008: no-assets/original-fighter build path where selected.
- CT-009 and CT-010: legal movement and sound provenance.
- CT-013: QA4 release-candidate campaign and this runbook.
