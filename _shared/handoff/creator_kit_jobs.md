# Creator kit: jobs for GPT and Hermes

Goal: another creator drops assets in a folder, picks mechanics from a list, runs one command, and gets a playable fighter, with no AI needed.
Written 29 December 2026 against main at 9c43d0b.

How to use: start Codex, paste the "Start" text and put the job's id in the first line. One job per session.
Order: C1, C2, C4, C5 and C8 can run at the same time. C3 needs C1 and C2. C6 needs C1 to C5. C7 comes last.

## Start (paste this)
```
Do job C1 (change the id) from "E:\AI Projects\FightingEngine Character Creation Pipeline\_shared\handoff\creator_kit_jobs.md".
Read the parts "Rules" and "Shared contract" and that one job, nothing else in the file. Work until its "Done when" is met, then report in under 15 lines.
```

## Rules
- Work in a git clone, one per job: `git clone https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1 "%USERPROFILE%\creator-kit\<job id>"`. The E: folder is not a clone: read it, never write to it.
- Branch `creator-kit`: check it out from origin; if it does not exist, make it from origin/main. Commit there and push there. Before a push: `git pull --rebase`. Never push to main, never force-push.
- Read `AGENTS.md` first, then only the files the job names. No subagents.
- Do not change `05_generate/`, `04_blender/`, `07_test/tools/regression.py`, `_shared/fairness/`, any existing fighter, or `.github/`. The six fighters must build exactly as before.
- Only C6 may change `pipeline.py`, `_shared/steps.json`, `.gitignore`, `AGENTS.md` and `README.md`. The other jobs deliver tools that run by themselves.
- The repository is public. Never commit game files, models, clips, sounds, engine files, keys or personal data. Test data is made by code inside the test. Before a push run `git diff --stat origin/creator-kit` and read the list.
- Python standard library plus numpy and Pillow. No new packages. `pipeline.cmd` shows how to find FightingEngine's Python.
- Don't guess. A fact you can't find in a file is written down as unknown. "Works in the simulator" is never "confirmed".
- Tests: `python -m unittest discover -s 07_test/unit`. They must pass without FightingEngine, Blender or game files. Run only the failed ones while fixing.

## Shared contract
**The folder a creator hands in** (anywhere on disk, never in git):
```
<folder>/
  body.glb           model with skeleton and weights          required
  clips/             *.glb with animations, or clip *.json    required: idle, walk, one jab, one launcher
  moves.csv          columns as in characters/_template       optional, a starter table is made
  mechanics.json     {"use": ["power_gauge"], "settings": {"power_gauge": {"bars": 3}}}   optional
  overrides.json     merged last into recipe.json, wins over everything detected          optional
  portrait.png, voice/*.wav                                   optional
```
**Every problem is one dictionary:** `{"id": "CLIP_MISSING", "level": "error" or "warning", "where": "moves.csv line 4", "what": "...", "why": "...", "fix": "..."}`. Plain words, no stack trace. Tools collect all problems and show them together.
**Every tool** has functions that return data, plus `main(argv) -> int` (0 = fine, 1 = problems, 2 = wrong use), and `--json` for machines.
**Files:** C1 `_shared/tools/validate.py` · C2 `02_normalize/tools/glb_import.py` · C3 `_shared/tools/kit.py` · C4 `_shared/tools/mechanics.py`, `_shared/mechanics/*.json` · C5 `_shared/tools/extract.py`, `games/*/adapter.json` · C6 `_shared/tools/go.py` · C8 `import_tool/`.

## C1 Validator without the engine (GPT-5.6, high)
Read: `05_generate/tools/build_character.py` (docstring, `parse_input`, `read_moves`, `find_clips`, `main` up to the `--check` return), `characters/_template/`, `characters/zaki/recipe.json`.
Problem: `build_character.py --check` stops unless the editor import exists, so a creator learns of a typo only after Blender and the import.
Build `validate.py <name or recipe path>`: checks JSON syntax with the line, required blocks, unknown keys with the nearest known name, that paths exist, every row of the move table, clip and bone names, frames inside the clip, strings whose earlier move is missing, movement clips. Take the allowed values from the code you read. Do not import `build_character.py`; note in the docstring that the two must agree.
Done when: unit tests cover each problem id with made-up data; the six existing recipes are run and each result is explained (missing game files in the clone are warnings, not errors); the template gives clear errors about its placeholder paths.

## C2 Generic GLB reader (GPT-5.6, high)
Read: `05_generate/tools/add_clips.py`, `games/project_justice/tools/pj_extract.py` (how it writes the GLB, skeleton and clips), `_shared/tools/static_glb.py`, `find_clips` in `build_character.py`.
Problem: every game has its own reader, but a creator with an ordinary rigged GLB has none.
Build `glb_import.py <body.glb> <clips folder> <out>`: reads the skeleton and all animations, writes `skeleton.json` and one clip JSON per animation at 60 fps in exactly the form `add_clips.py` reads. Handle glTF LINEAR, STEP and CUBICSPLINE, quaternion sign flips, units, missing channels (use the rest pose), and a report of bones, root bone, height, clip names and lengths. Work out axes and rotation signs from the two files above and write the convention into the docstring.
Done when: a made-up three-bone GLB goes in and comes out with joint positions equal to 1 mm in a unit test. On Jesse's PC, also read `01_extract/raw/project_justice/zaki/zaki_c1.glb` and compare the skeleton with `zaki_skeleton.json` beside it; report the largest difference. Do not copy those files. FBX, VRM and BVH are out of scope: the message says "export as GLB from Blender".

## C3 From folder to character (GPT-5.6, high) - after C1 and C2
Read: `pipeline.py` (`new`), `characters/_template/`, `characters/zaki/recipe.json`, the tools of C1 and C2.
Build `kit.py <name> <folder> [--game original] [--dry-run]`: makes `characters/<name>/` from the template if missing, runs the GLB reader into `01_extract/raw/creator/<name>/`, fills recipe paths, height, root bone, rig roles and movement clips from clip and bone names, writes a starter `moves.csv` when none is given, merges `overrides.json`, then runs the validator. Every guess goes into `characters/<name>/detected.md` with its reason and the exact override that changes it. An uncertain guess is a warning, never silent. A second run keeps what the person edited by hand.
Done when: a made-up folder becomes a recipe that validates with no errors; running it twice changes nothing; bone names in Mixamo and VRM style are both recognised in tests.

## C4 Mechanics as building blocks (GPT-6-luna, high)
Read: `_shared/mechanics_catalogue.md`, the docstring of `build_character.py`, and the docstrings of `supers.py`, `throws.py`, `combo_limit.py`, `anti_air.py`, `shots.py`, `rules_2d.py`, `held.py` in `05_generate/tools/`.
Build one JSON per mechanic in `_shared/mechanics/`: `id`, `title`, `what` (one plain sentence), `block` (the recipe key), `defaults`, `settings` (name, type, range or "unknown", meaning), `needs`, `conflicts`, `source` (tool and an example fighter), `state` ("recipe setting" or "needs code"). Only mechanics that are switched on by the recipe's `sheet` count as "recipe setting". The rest are listed as "needs code" and `add` refuses them with the reason.
And `mechanics.py list | show <id> | add <character> <id> [key=value ...] | remove <character> <id>`: changes only that block of `recipe.json`, keeps everything else, writes a `.bak`.
Done when: add then remove gives back the same recipe content; an unknown id, setting or type gives a helpful message; every "recipe setting" default was compared with the docstring or a real fighter, and the report says which.

## C5 Known games by one command (GPT-6-luna, high)
Read: `games/*/EXTRACT.md`, `games/project_justice/format.md`, the Zaki commands in `README.md`, the usage lines of the tools they name.
Build `games/<game>/adapter.json` for Bloody Roar Extreme, KOF: Maximum Impact, Project Justice, Street Fighter EX2 Plus, Fighter Maker and MUGEN: inputs to ask for, fighter codes known from the documents, commands as lists with placeholders, which Python (engine or Blender), expected outputs, what a person must still do, `tested` (which fighter). Tekken 8 gets one that only prints its manual steps.
And `extract.py <game> <fighter> --source PATH [--out PATH]`: shows the commands. With `--run` it runs them, stops at the first failure, then compares the outputs. It never overwrites a finished `moves.csv`: `pj_table.py` does, so save it first and put it back.
Done when: unit tests cover placeholders, missing inputs and the saved table with a fake tool; every adapter file is checked for existing tool paths.

## C6 One command (GPT-5.6, high) - after C1 to C5
Read: `pipeline.py`, `_shared/steps.json`, `_shared/by_hand.md`, the new tools' docstrings.
Build `go.py <name>`: runs the next unfinished command step again and again and stops only where a person has to look (the rig picture, the editor) or at an error; it says what to look at and which command continues. `go <name> --ok <step>` records the person's yes in `characters/<name>/progress.json`. Validate before every expensive step.
Connect all tools: `pipeline kit | validate | mechanics | extract | go`. Every old command must behave as before. Add `progress.json` and `*.bak` to `.gitignore`, one row to the table in `AGENTS.md`, a short part to `README.md`.
Done when: tests with a made-up steps file cover run, stop, continue, failure; `python pipeline.py`, `items` and `status zaki` give the same output as on main.

## C7 Guide and end-to-end trial (GPT-6-luna, high) - last
Write `_shared/creator_quickstart.md` for a person without AI and without programming: what to prepare, the folder, five commands, the two moments to look, changing a mechanic, ten common errors. At most two pages. Follow it literally with a made-up folder and list each point where the text and the tools differ; repair the text, report the tools.
Then, only if Jesse is at the PC and says yes: build one copy, `build_character.py characters/zaki/recipe.json --project Zaki-kit-test`, in the E: folder, and report the lint line. Nothing else runs there.
Done when: every command in the guide was run and its real output matches.

## C8 Import tool, first part (GPT-5.6, high) - independent
Read: `import_tool/PLAN.md` and `import_tool/ENGINE_FACTS.md` in the E: folder (they are not on GitHub). Work in the clone, folder `import_tool/`; copy the three .md files there.
Build Phase 1 of the plan, only for what the facts confirm: fighters, match rules, health bar images and thresholds, gauge images, combo callout images. Leave out title logo, stage list, keyboard and gamepad: their file facts are still open. Validators, one error table, add/remove/restore, backup before the first change, all-or-nothing writes. No window yet.
All tests use a made-up copy of the game folder. Never write to the installed game. Where the facts say "Partly" (minimum files of a fighter), check what the installed FightMan has, read only, and write the finding down.
Done when: each rule has a passing and a failing test, and a forced failure in the middle of a write leaves the made-up game folder unchanged.

## Second opinion (Hermes with Sonnet, or a fresh GPT-5.6 session) - after C6
```
Clone https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1, branch creator-kit. Compare it with main. Change nothing.
Look for: a way a person's edits or files get lost; a rule in _shared/tools/validate.py that disagrees with read_moves in 05_generate/tools/build_character.py; a changed old command in pipeline.py; paths with spaces that break; anything in the diff that comes from a game or names a person.
Run the unit tests. Report at most 10 findings, worst first, each with file, line, how to make it happen, and the smallest repair. Say what you could not check.
```

## Left for Claude, from Saturday 2 January
Read the `creator-kit` branch against main, the first real build with the regression, then the split of `gen_fe.py` into general and game code using the answer of Hermes job k2. Then `creator-kit` goes to main.
