# Fresh-user, no-assets pipeline test

This test answers: can a person with a clean computer and no game files, extracted assets, character model, existing FightingEngine project, or AI assistant create and test something useful by following the repository instructions?

It is separate from CT-002. CT-002 tests importing a fighter from a game the user owns. This test covers the Creator Toolbox's no-game-assets path and is the acceptance test for CT-008, the Training Dummy, and the first CT-001 prototype slice.

## Clean test conditions

Use a new Windows user account or a clean machine snapshot. Do not copy any of these into the test folder:

- `Projects/Paul`, `Projects/Terry`, `Projects/TrainingDummy`, or any generated project;
- `characters/*/raw`, extracted game files, `.blend`, `.glb`, `.uemodel`, game images, or audio;
- prior `characters/<name>/prototype.json`, test results, or local settings;
- a second checkout with hidden helper files that the test could accidentally use.

The tester may install the required tools: FightingEngine 0.1.0, Blender and the documented add-ons. Record exact versions and paths. The repository itself is the only project input. The tester must not ask an AI assistant to interpret instructions, repair files, choose values, or run hidden commands. A second run may use an assistant, but it is a different test and must not be mixed with the no-AI result.

## No-AI rule

The tester may copy commands from the repository and use ordinary Windows tools, a text editor, Blender, the FightingEngine editor, and a spreadsheet. They may not use ChatGPT, Claude, Copilot, an agent, generated scripts, or help from another person during the run. If the tester gets stuck, stop the run and record the exact step and question; do not repair the guide during the same run.

The tester should begin with only:

1. `README.md`
2. `_shared/by_hand.md`
3. this run sheet

They may follow links named by those documents when a step directs them to a contract or game blueprint. They should not search the repository for an implementation shortcut.

## Run sheet

Record the command, observed result, and evidence path for every row. Do not mark a row passed because a command exited successfully: inspect the generated files and open the result in the editor.

| # | Action | Pass condition | Evidence |
|---|---|---|---|
| 1 | Copy/clone the repository to a new folder and open a terminal there | The documented Windows entry command starts without a pre-existing character or project | terminal capture |
| 2 | Run `.\\pipeline` | It identifies required programs, prints the guide path, and does not require game files or hidden configuration | terminal capture |
| 3 | Run `.\\pipeline system --measure` | It prints a safe engine-count/test plan and does not modify the machine unless `--apply` is used | terminal capture; before/after file list |
| 4 | Run `.\\pipeline dummy` | `Projects/TrainingDummy` is generated from repository/sample data only; no game asset path is requested | generated project path |
| 5 | Open Training Dummy in the FightingEngine editor | It loads, starts a match, moves, guards, is hit, falls, gets up, and resets a round | screenshots/video and notes |
| 6 | Run all Training Dummy drills | The tester can trigger the documented inputs and see a meaningful result for each drill; missing behavior is recorded, not silently skipped | checklist with one result per drill |
| 7 | Run `.\\pipeline checklist` | A new tester can find the checklist, understand what is being tested, and save results without programming | saved result file and screenshot |
| 8 | Follow `_shared/prototype_a_character.md` through the six-slot Paul picker trial, using only repository-legal/reference data | The picker can show clips by reference, explain source/license restrictions, and save a valid prototype selection without copying game assets into the repository | `prototype.json`, source/licence report |
| 9 | Build the saved prototype with the documented command | A rough fighter project is generated without KOF/Tekken/Bloody Roar files; build errors identify the exact missing input | generated project, build log |
| 10 | Open the prototype in the editor | The fighter is playable with at least idle, walk, one jab, one launcher, and one special/super; borrowed behavior is listed | screenshots/video and `borrowed.md` |
| 11 | Delete the generated project and repeat from the saved source files | Rebuild gives the same result and does not depend on stale generated files | clean rebuild log |
| 12 | Run the relevant smoke/regression checks | The result is recorded as simulator-only or editor-confirmed; no claim of manual success is made from simulation alone | command output and checklist |

## No-AI acceptance

The no-AI workflow is technically functional only if a tester who can copy commands but cannot program can complete rows 1–7 from the three starting documents, without asking what a command means or where the next step is. Rows 8–11 are the stronger Creator Toolbox acceptance test and remain blocked until CT-008 and CT-001 exist.

Report both results separately:

- **No-AI setup/tooling:** rows 1–7, pass or fail.
- **No-AI character creation:** rows 8–11, pass or fail or blocked by a named missing tool.

Do not convert a failure into a pass by giving the tester an answer during the run. Repair the guide or tool, reset the clean environment, and repeat the same run.

## What counts as a failure

- A command depends on a generated project, another character's private files, or a game installation without saying so.
- The guide names a command or path that does not exist.
- A missing asset produces a vague traceback instead of an actionable message.
- A generated project opens but cannot be tested in the editor.
- A prototype silently borrows a game asset or has no source/licence record.
- A rerun changes because stale generated files were left behind.
- The checklist cannot distinguish simulator output from editor confirmation.

For every failure, record the exact command, the first incorrect output, the expected behavior, and the smallest guide/tool change that would fix it.

## Current expected stopping point

The repository can currently test the toolchain and Training Dummy path. The complete no-assets character path is not yet proven: CT-008 must make the KOF-like rules work on the sample/FightMan body without KOF files, and CT-001 must provide the picker-to-`prototype.json` build path. Do not report the no-assets pipeline as complete until rows 8–11 pass on a clean machine.

## Related contracts

- `_shared/by_hand.md` — user-facing commands and general character path
- `_shared/game_blueprints.md` — game rules and implementation contracts
- `_shared/prototype_a_character.md` — move-picker design
- `characters/jessica/plan.md` — first original/no-game-assets fighter
- `07_test/qa/START_HERE.html` — editor QA package entry point
