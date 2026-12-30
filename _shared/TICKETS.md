# Project Tickets

Simple project tracker. Keep one row per task.

**Statuses:** `TODO` · `IN PROGRESS` · `BLOCKED` · `DONE`

## Creator Toolbox

| ID | Task | Status | Done when |
|---|---|---|---|
| CT-001 | Prototype picker to playable fighter build | IN PROGRESS | `prototype.json` builds an editor-openable fighter |
| CT-002 | Clean-PC/no-AI acceptance run | IN PROGRESS | `_shared/qa4_fresh_install_runbook.md` rows 1–17 are recorded |
| CT-003 | Training Dummy editor validation | TODO | All drills pass in the editor |
| CT-004 | Training Dummy own throws, launcher, and getting-up kicks | TODO | All requested dummy behaviors are editor-tested |
| CT-005 | Full 819-result regression | BLOCKED | Full post-change run completes without memory blocking |
| CT-006 | Complete Game Blueprints | IN PROGRESS | Blueprint contract passes for all priority games |
| CT-007 | Editor checklist | TODO | Checklist is completed and saved |
| CT-008 | Jessica full no-assets fighter | IN PROGRESS | Full move set builds and passes fresh-copy testing |
| CT-009 | Jessica legal movement clips | TODO | Every clip has an accepted source/license |
| CT-010 | Jessica legal voice and sound assets | TODO | Every sound has an accepted source/license |
| CT-011 | Finished UI theme | TODO | Menus, title screen, fonts, logo, and fight bars are editor-verified |
| CT-012 | More combos for the six fighters | TODO | Required combo list is tested and recorded |
| CT-013 | QA4 fresh-install release candidate | IN PROGRESS | Automated RC is merged; fresh-install, new-game onboarding, fresh-owned-asset, rebuild, safety, and editor evidence still need a human record in the QA4 matrix |
| CT-014 | No-AI import planner and route cards | DONE | `pipeline route`, `pipeline import`, route-card tests, and documented blocked-route behavior pass |
| CT-015 | Offline tool doctor and provenance manifest | DONE | Tool availability and local provenance helpers pass synthetic and strict extraction tests |
| CT-016 | No-AI/low-AI user guide | DONE | `_shared/ai_assisted_import.md` documents references, checkpoints, blocked routes, and private-use boundaries |
| CT-017 | Parallel Virtua Fighter 4 character lanes | IN PROGRESS | Wolf's character-local four-motion slice is prepared; Aoi and Lei-Fei lanes remain in progress, while shared VF4 extraction/mechanics and editor validation remain blocked |

## Characters

| ID | Character | Task | Status |
|---|---|---|---|
| CH-001 | Paul | Face and facial motion | TODO |
| CH-002 | Paul | Heat wall setup | TODO |
| CH-003 | Paul | Dummy side/back/back-turned throws | TODO |
| CH-004 | Paul | Back-turned tech trap | TODO |
| CH-005 | Paul | Tekken 3 red gi | TODO |
| CH-006 | Alice | Triple Somersault final hit | TODO |
| CH-007 | Alice | Combo failures | TODO |
| CH-008 | Alice | Wall strength | BLOCKED |
| CH-009 | Alice | Face, hair, fingers, clothes | TODO |
| CH-010 | Terry | Cap, hair, and jacket motion | TODO |
| CH-011 | Terry | Fire effects | TODO |
| CH-012 | Donald | Apple detonation | TODO |
| CH-013 | Zaki | Charged fan attacks | TODO |
| CH-014 | Zaki | Visible fan during fan attacks | TODO |
| CH-015 | Zaki | Tardy Counter damage | TODO |
| CH-016 | Powered Akira | Aim the air Skull Slice | TODO |
| CH-017 | Zaki / Powered Akira | Hands | TODO |
| CH-018 | Zaki / Powered Akira | Original combos | TODO |
| CH-019 | Skullomania | Finish FightingEngine build | TODO |
| CH-020 | Wolf | First Virtua Fighter 4 Evolution slice | TODO |
| CH-021 | Aoi | Build after shared VF4E readers | TODO |
| CH-022 | Steve | Begin after toolbox gate | TODO |
| CH-023 | New Bloody Roar fighter | Begin after toolbox gate | TODO |
| CH-024 | Ryu or Ken | Street Fighter 4 fighter | TODO |
| CH-025 | Street Fighter III fighter | Begin after toolbox gate | TODO |
| CH-026 | Hugo | Begin after toolbox gate | TODO |
| CH-027 | Virtua Fighter 4 Evolution | Remaining game research | DONE |

## Stages

| ID | Stage | Task | Status |
|---|---|---|---|
| ST-001 | Dojo | Verify walls, breaks, railing, drop, camera, reset | TODO |
| ST-002 | Existing stages | Build and editor-test every current stage | TODO |
| ST-003 | Stage interactions | Test splats, ring-outs, floor changes, and resets | TODO |
| ST-004 | Stage assets | Replace stand-ins and record licenses | TODO |
| ST-005 | Stage documentation | Add dimensions, boundaries, build commands, and QA notes | TODO |

## Completed

| ID | Task | Evidence |
|---|---|---|
| DONE-001 | Prototype picker tasks 1–5 | Automated checks passed |
| DONE-002 | `pipeline prototype <name>` routing | Invalid-name and sample fallback checks passed |
| DONE-003 | Prototype local server/API | HTML and API returned HTTP 200 |
| DONE-004 | Training Dummy drill diagnostics | Focused tests passed |
| DONE-005 | Training Dummy low-parry states | Focused test passed; build lint clean |
| DONE-006 | Free Training Dummy build | `lint: 0 errors, 0 warnings` |
| DONE-007 | Jessica bounded FightMan slice | Build and `test_j1.py` passed |
| DONE-008 | CT-007 simulator throw report | Unit tests passed |
| DONE-009 | CT-002 fresh-user preflight documentation | Run sheet and checks added |
| DONE-010 | Game Blueprint audit packages | KOF, Bloody Roar Extreme, SFIII, and SFIV audits added |
| DONE-011 | Local-source permission documentation | Source and provenance rules documented |
| DONE-012 | Python/unit validation | 7/7 discovered tests passed |
| DONE-013 | Virtua Fighter 4 Evolution rules | Rules documented and checked |
| DONE-014 | Lei-Fei stance table | Stance table documented |
| DONE-015 | Donald move names | Names documented |
| DONE-016 | Terry hit slow motion check | Checked and documented |
| DONE-017 | Zaki fan research | Checked and documented |
| DONE-018 | Additional combo research | Checked and documented |
| DONE-019 | QA4 automated release-candidate package | PR #5 merged; preflight, 10-test suite, strict ResourceWarning run, compilation, diff checks, and required GitHub checks passed |
| DONE-020 | No-AI import workflow | Route cards, `pipeline route`, and read-only `pipeline import` planner merged on `dev`; 4 route tests and 17 tool tests passed |
| DONE-021 | Offline import support helpers | Tool doctor and provenance manifest merged on `dev`; extraction suite passed 13 tests in normal and strict modes |
| DONE-022 | Private no-AI/low-AI guidance | `_shared/ai_assisted_import.md` added and linked from QA4 import documentation; whitespace checks passed |
| DONE-023 | Wolf character-local slice package | Wolf's intake, move table, recipe target height, plan, and editor checklist merged on `dev`; missing VF4E source data remains explicitly recorded |
| DONE-024 | Aoi character-local slice package | Aoi's intake, inactive thin-slice moves, recipe height, controls, plan, and editor checklist merged on `dev`; reversal data remains explicitly unverified |
| DONE-025 | Lei-Fei character-local slice package | Lei-Fei's stance table, disabled move candidates, provisional aliases, plan, and editor checklist merged on `dev`; stance transitions remain explicitly unverified |
| DONE-026 | SFIII/SFIV route-card coverage | Added repository-backed `unknown` route cards and planner-block tests for Street Fighter III: 3rd Strike and Street Fighter IV; extraction and weighted-rig gaps remain explicit |
| DONE-027 | Prototype pick validation | Added `pipeline prototype jessica check` to validate saved picks against the active clip index; 3 focused tests and a 17-pick Jessica sample pass, while recipe/move generation remains open |
| DONE-028 | Training Dummy deterministic drill coverage | Added seven CT-003 drill checks, CT-004 throw/kick checks, and the 11-drill editor checklist; hands-on editor validation remains open |
| DONE-029 | Alice/Terry combo audit | Added two deterministic Alice combo replay cases and editor checks; corrected two Terry combo labels without changing inputs or thresholds; Alice editor confirmation remains open |
| DONE-030 | Prototype timing and handoff validation | Extended the prototype checker to reject inconsistent timing and invalid damage, report missing handoff data, and flag retiming; recipe conversion remains blocked by missing motion, skeleton, geometry, and mappings |
| DONE-031 | QA4 evidence worksheet | Added the 17-row CT-002/CT-013 evidence worksheet with matrix mapping, provenance records, evidence classifications, stop conditions, and retry procedures; all human gates remain not run |
| DONE-032 | Alice throw-break editor checklist | Added eight individually recordable CT-007 checks for normal and command throws, correct/incorrect break inputs, no-input baselines, and both facing directions; human observations remain pending |
| DONE-033 | KOF/Bloody Roar throw-break documentation | Distinguished native throw-break rules from engine settings and added repository-backed boundary/editor checks for Terry and Alice; runtime boundaries remain unverified |
| DONE-034 | Jessica asset provenance validator | Added separate reviewed-coverage checks for movement and audio ledgers, with documented exit codes and limits; all 21 records remain missing pending genuine source and rights evidence |
| DONE-035 | UI theme validation and acceptance handoff | Added finite logo geometry validation, six deterministic tests, and an asset provenance/build/editor acceptance checklist; finished theme assets and editor evidence remain pending |
| DONE-036 | VF4 MRG extraction boundary | Added a synthetic nested disc/CVM inventory test and clarified the MRG evidence/stopping checklist; MRG layout and compression remain unverified, so fighter import stays blocked |
| DONE-037 | Repeatable combo simulator coverage | Recorded 15 matching two-play simulator cases for Paul, Donald, Zaki, and Powered Akira, including new Paul and Donald routes; editor confirmation and full regression remain pending |
| DONE-038 | QA4 worksheet preflight validation | Added fail-closed validation for the blank 17-row worksheet, matrix mappings, required columns, stop conditions, empty IDs, and `NOT RUN` defaults; human acceptance remains pending |
| DONE-039 | Prototype handoff readiness check | Added `pipeline prototype <name> handoff`, a read-only fail-closed report for missing motion files, skeleton, hit geometry, active windows, input mappings, and source fields; no recipe or editor result is fabricated |
| DONE-040 | Tekken 7 blueprint boundary | Added an explicit blocked Tekken 7/Steve route card, evidence checklist, blueprint index entry, and route regression; platform, release, reader, and source format remain unknown |
| DONE-041 | Training Dummy editor checklist validator | Added deterministic validation for all 11 CT-003/CT-004 checklist rows against the free drill manifest, including names, numbering, duplicates, instructions, and result fields; editor verification remains pending |
| DONE-042 | Remaining blueprint route boundaries | Added explicit blocked route cards and coverage tests for Tekken 3 and Virtua Fighter 5; neither game has a verified extraction route |
| DONE-043 | Combo mirror-result consistency test | Added offline validation for all 15 Paul, Donald, Zaki, and Powered Akira mirror entries against their existing combo schema, minimum hits, and finite damage values; simulator/editor evidence remains limited as documented |
| DONE-044 | Editor checklist evidence validator | Added offline validation for checklist row identities, required fields, saved evidence states, and explicit `NOT RUN`/unverified output; Paul still fails with duplicate `O9` and undisplayed `AA1`, while the other five checklists pass |

## How to update

- Change only the ticket row involved.
- Move completed work to `DONE` only after its stated evidence exists.
- Use `BLOCKED` when the next step requires the user, editor, clean machine, legal decision, or unavailable source data.
- Add a short evidence note to the `Completed` table when closing a ticket.
