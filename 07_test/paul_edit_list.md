# Paul: edit list for the next phase

Started 2026-12-26. Everything the user reports from hands-on testing goes here, one row per item, in the user's words.
Items 1-17 of `paul_open_items.md` are built and pass in the simulator, but the user has not tested them by hand since.

## Start here (new session)
1. Read `../KNOWLEDGE.md`, then this file. `paul_open_items.md` only for the history of an item.
2. Run `07_test/tools/regression.py`. It must print "no changes" before the first edit; if not, find out why first.
3. Take the items in the user's order unless they set priorities. Group items that touch the same file into one rebuild.

## Edits
Status: new → building → **needs your test** → confirmed. Use "blocked" with the reason. Only the user's own test makes an item confirmed.

| # | Report (user's words) | Cause | Fix (where) | Status |
|---|---|---|---|---|

## What helps in a report
- the input (Tekken notation), and what happened against what should happen;
- the situation: standing, crouching, airborne, floor or wall; hit, counter hit or block; close or far; which side;
- every time or sometimes; for looks and sound, a screenshot or clip helps, because the simulator can't see or hear.

## Where each kind of change goes
Never edit `Projects\Paul` or `Projects\TekkenDummy`: both are deleted on every rebuild.

| Change | Edit | Rebuild |
|---|---|---|
| Damage, active frames, hitboxes, hit reaction of a move | `06_mechanics/mechanics_paul.json` (`hits_override`, `reactions`) | `rebuild_paul.py` |
| All damage at once | DAMAGE_SCALE in `gen_fe.py` | both |
| Throws and hit-grabs | `throws`, `throw_pairs`, `hit_throws` in `mechanics_paul.json` | `rebuild_paul.py`; both for the front 1+3 / 2+4 pairs (`V_pljn`, `asagao`), which the opponent shares |
| Heat, Rage, rounds, slow motion | `mechanics_paul.json` | `rebuild_paul.py` |
| Input windows, string delay, movement cancels, stances | `gen_fe.py` (STRING_DELAY, `movement_extra`, `movement_routes`) | `rebuild_paul.py` |
| Missing move or cancel from Tekken's data | `03_spec/tools/build_spec.py`, then `add_cancel_timing.py` | `rebuild_paul.py` |
| Missing animation | `add_clips.py` (ADDED_CLIPS in `rebuild_paul.py`), name in `03_spec/clips.json` | `rebuild_paul.py` |
| Techs, wakeup kicks, rolls (both fighters) | `tekken_floor.py` (FLOOR, ROLLS, `add_wakeups`, `add_techs`) | both |
| The opponent's standing moves and buttons | `build_dummy.py` (`standing_routes`) | `build_dummy.py` |
| An extra route or cancel by hand | `extra_commands` in `mechanics_paul.json` | `rebuild_paul.py` |
| Any other engine field on one move | `state_fields` in `mechanics_paul.json` | `rebuild_paul.py` |
| Textures, eyes, hair | `02_normalize/tools/bake_textures.py`; materials in `assemble_project.py` | `rebuild_paul.py` after baking |
| Model shape, weights, bones | `04_blender/paul_retro_build.blend`, new export and editor import | all stages from 4 |
| Sounds | `05_generate/audio/paul`, `hit_sound` under `state_fields`; common Tekken hit sounds still need an FModel export | `rebuild_paul.py` |

## For every item
1. Find the cause; check frames and hit reactions against https://wavu.wiki/t/Paul_movelist and `03_spec/tools/dump_cancels.py`.
2. Change the source, rebuild, lint 0 errors.
3. Play the case with `simulate.py`, then `regression.py`: every changed line must be intended. Then `regression.py --save`.
4. Add a line to KNOWLEDGE.md's symptom table, fill in the row above, copy the changed tracked files to a clone of the repo, commit as
   fisharu and push. Never commit game assets or FightingEngine files.
5. Tell the user what to test: input, situation, expected result.

## Known gaps (not on the list unless the user adds them)
- Throw breaks: no engine setting found. Low parry, and the opponent's side, back-turned and back throws: not built.
- The opponent's standing moves have FightMan's frame data, so don't judge punishes with them.
- Common Tekken hit sounds; wakeup options in the Move List panel; b+3 / b+4 from the floor roll out of range after a launch.
- Rage Art (df+1+2), win and lose pose, eyes, hair and wrists have never been checked by hand in their current form.
