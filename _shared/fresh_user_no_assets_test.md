# Fresh-user, no-assets pipeline test

This test answers: can a person with a clean computer and no game files, extracted assets, character model, existing FightingEngine project, or AI assistant create and test something useful by following the repository instructions?

It is separate from Q3. Q3 tests importing a fighter from a game the user owns. This test covers the Creator Toolbox's no-game-assets path and is the acceptance test for J1, the Training Dummy, and the first U2 prototype slice.

## Clean test conditions

Use a new Windows user account or a clean machine snapshot. Do not copy any of these into the test folder:

- `Projects/Paul`, `Projects/Terry`, `Projects/TrainingDummy`, or any generated project;
- `characters/*/raw`, extracted game files, `.blend`, `.glb`, `.uemodel`, game images, or audio;
- prior `characters/<name>/prototype.json`, test results, or local settings;
- a second checkout with hidden helper files that the test could accidentally use.

Install FightingEngine 0.1.0 including Characters/FightMan, the editor and bundled runtime. Use a writable installation and checkout, a local browser and PowerShell. Record versions, paths and repository revision privately. No separate Python, Blender or game is required here. Keep any assisted run separate.

## No-AI rule

The tester may copy commands from the repository and use ordinary Windows tools, a text editor, Blender, the FightingEngine editor, and a spreadsheet. They may not use ChatGPT, Claude, Copilot, an agent, generated scripts, or help from another person during the run. If the tester gets stuck, stop the run and record the exact step and question; do not repair the guide during the same run.

The tester should begin with only:

1. `README.md`
2. `_shared/by_hand.md`
3. this run sheet

They may follow links named by those documents when a step directs them to a contract or game blueprint. They should not search the repository for an implementation shortcut.

## Run sheet

Record the command, observed result, and evidence path for every row. Do not mark a row passed because a command exited successfully: inspect the generated files and open the result in the editor.

1. Open the new folder containing pipeline.cmd in Explorer, type `powershell` in its address bar and press Enter. Keep this window for all commands. For a custom install substitute the folder containing Editor.exe below. Check the Projects folder there for previous builds before proceeding.

   ```powershell
   if (!$env:FE_DIR) { $env:FE_DIR = "$env:LOCALAPPDATA\Programs\FightingEngine\0.1.0" }
   $py = "$env:FE_DIR\Runtime\python\python.exe"
   & $py --version
   ```

2. Run `.\pipeline` and check the guide path and engine entry. Blender and add-on warnings are irrelevant here. Run `.\pipeline fresh-check` and expect `Setup files missing: 0`. Stop on missing files. This checks selected paths only, without verifying permissions, versions or cleanliness.
3. Run `.\pipeline system`. Save the engine count and plan. Record any missing suite data such as the generated Dojo stage. Skip the timing suggestion. `--measure` needs Projects/Paul and saves timings.
4. Close the editor. Run `.\pipeline dummy`. Expect `errors: 0` and inspect the printed Projects/TrainingDummy folder for character.fedef. Rebuilding replaces the marked folder.
5. Open TrainingDummy in the engine editor and test against another TrainingDummy. Check movement, guard, taking a hit, falling, rising and round reset. Record video or screenshots. Check Test > Controls for directions and buttons (1/2/3/4 default to D/F/C/V).
6. Stay close and tap H once per drill, Y to go back and T to stop. Log the display and actual response separately for each number. Wait between attacks. Expect 1 jab, 2 elbow, 3 low kick, 4 mixed heights, 5 jab then straight, 6 throw (try breaking with either punch), 7 launcher (try blocking), 8 repeated jabs, 9 counterattack when you attack, 10 sidestep when you attack, 11 crouch. While down try 3 for low and 4 for mid. Save these editor notes separately and close the editor.
7. Run `.\pipeline checklist`. Leave it running and open http://127.0.0.1:8765/paul in a browser. Enter “Save test only” in a notes field without grading a move. Wait for save, reload and verify the note and `characters/paul/test_results.json`. Stop with Ctrl+C. This tests persistence only. There is no dummy checklist page. Keep the test file local.
8. Run `& $py _shared/prototyper/check.py all` and save each task result. Stop the creation branch on missing components. Even five passes require a separate browser trial of the six slots, source/licence review and saved prototype.json described in [the picker plan](prototype_a_character.md).
9. Require a documented builder consuming that selection without game files. Save its command, log and project path. Mark blocked if unavailable.
10. In the editor verify idle, walk, jab, launcher and one special or super. Save footage and the borrowed moves list.
11. Close the editor, move only the generated prototype project aside and repeat step 9 from saved inputs. Compare moves and borrowed sources.
12. Independently after step 4, with editor and other tests closed, run `& $py 07_test/tools/test_training_dummy.py`. Save the output. Expect one unittest ending in OK covering throw, break, launcher, manual launcher and both rising kicks. Label it simulator-only. Full roster regression requires additional built projects and stages.

## No-AI acceptance

Report setup and tooling (1–7), character creation (8–11) and simulator (12) separately. Record pass, failure or the exact blocker and unrun steps. After a repair reset the environment before repeating.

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

Jessica has a separate FightMan prototype. Run `& $py characters/jessica/build.py` for that optional example with the editor closed. It replaces a marked Projects/Jessica. It does not consume picker selections. This checkout lacks tune.py, picker_server.py and picker.html under _shared/prototyper and has no documented selection-to-project command. Prior verification notes alone cannot establish availability. Clean no-AI and editor results still require a human run.

## Related contracts

- `_shared/by_hand.md` — user-facing commands and general character path
- `_shared/game_blueprints.md` — game rules and implementation contracts
- `_shared/prototype_a_character.md` — move-picker design
- `characters/jessica/plan.md` — first original/no-game-assets fighter
- `07_test/qa/START_HERE.html` — editor QA package entry point
