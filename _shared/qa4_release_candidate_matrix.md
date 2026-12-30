# QA4 release-candidate matrix

Run this matrix once on a clean Windows machine after the QA4 branch is assembled. It is the owner-facing manual test package; it is not a result sheet and contains no passes by default.

| ID | Test | Owner | Hard pass condition | Evidence |
|---|---|---|---|---|
| QA4-01 | Fresh Windows user or clean snapshot | Manual | No prior checkout, generated project, raw asset, credential, or result is reachable | snapshot ID |
| QA4-02 | Clone and repository status | Automated + manual | Clone is clean; documented entry command starts | clone log |
| QA4-03 | Tool discovery | Automated + manual | `.\pipeline` identifies installed/missing tools with actionable paths | terminal capture |
| QA4-04 | Machine plan | Automated | `.\pipeline system --measure` prints a plan and does not apply settings | output + file diff |
| QA4-05 | QA4 preflight | Automated | `python 07_test/tools/qa4_preflight.py` passes repository checks and labels manual gates pending | report |
| QA4-06 | Training Dummy baseline | Build + editor | `.\pipeline dummy` builds; editor loads, starts, moves, guards, gets hit, falls, gets up, resets | build log + video |
| QA4-07 | Fresh owned source intake | Manual | One authorized source is recorded locally without copying proprietary data into Git | provenance record |
| QA4-08 | New-game entry | Manual + static | `games/<game>/game.md` records the source format, platform/release, tools, outputs, rules, controls, unknowns, and local-only boundaries | game guide review |
| QA4-09 | New-game extraction route | Manual + static | `EXTRACT.md` or the game guide is sufficient to locate the extractor, raw output, manifest step, and missing-data behavior; unverified commands remain TODO | guide + command log |
| QA4-10 | New-game format and blueprint | Manual + static | Reader/format notes and `_shared/game_blueprints.md` coverage identify controls, rules, move data, source mapping, tests, and explicit unknowns | blueprint review |
| QA4-11 | Extract and manifest | Manual + static | New-game route works from the fresh source; manifest names contents and missing items | local manifest |
| QA4-12 | Normalize and inspect | Manual | Model, first clips, textures, and sound meet Stage 2 checks | local inspection notes |
| QA4-13 | Spec and provenance | Static + manual | Spec values have sources; unknowns are explicit; borrowed assets have records | spec review |
| QA4-14 | Build imported asset | Build + editor | Generator reports `errors: 0`, and a project opens with the minimum move slice | log + editor capture |
| QA4-15 | Clean rebuild | Manual + build | Generated project is deleted and rebuilt reproducibly from retained source/spec inputs | two inventories/logs |
| QA4-16 | Prototype/no-assets path | Manual + editor | Picker saves a valid `prototype.json`; documented build makes an editor-openable rough fighter without game files | JSON + editor capture |
| QA4-17 | Checklist and regression | Automated + manual | Relevant checks pass; results distinguish simulator from editor confirmation | output + checklist |
| QA4-18 | Submission safety | Automated + review | Dry-run submission check finds no prohibited assets, credentials, engine files, or private data | dry-run output |
| QA4-19 | Release candidate decision | Owner | Every row has evidence; no `BLOCKED` or unexplained failure remains | signed matrix |

## Result vocabulary

Use `PASS`, `FAIL`, `BLOCKED`, or `NOT RUN`. Attach one evidence class: `STATIC`, `BUILD`, `SIMULATOR`, `EDITOR`, `CLEAN-MACHINE`, or `LEGAL`. Simulator output never closes an editor or clean-machine row. Do not mark QA4-19 `PASS` until QA4-01 through QA4-18 have evidence.

## Required reset

If a guide or tool changes after a failure, restore the clean snapshot and rerun every affected row. Keep the failed run; it is part of the release-candidate evidence.
