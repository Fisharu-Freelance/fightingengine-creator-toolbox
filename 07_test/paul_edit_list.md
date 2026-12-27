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
| 1 | Moves that should hit grounded don't. Examples b4, d4, ff4, db2, qcf3, qcb3, | No attack had the engine's `hits_down` flag, the target list left out lying opponents, and fists and feet pass 0.7 m above the body | Wavu levels in capitals (L, M) set `ground` in `build_spec.py`; flag, no target list and an upright hitbox down to the floor (`floor_reach()`) in `gen_fe.py`. f,F+4 connects from about 2.1 m, it leaps over anything closer | built; works in the simulator, **needs your test** |
| 2 | d1,4,2 performs the 4 animation twice. | The game swaps to a copy of the kick that goes on to the punch by itself; we stopped at the copy | `THROUGH` in `build_spec.py`: straight to the punch (`k_rakuyo`) | built; works in the simulator, **needs your test** |
| 3 | Moves that are only available when the opponent is grounded do not work. Example is Paul's d2 where he punches into the ground and hits grounded and as a low. | The game turns d+2 into another move when the opponent is down; not read | `GROUNDED_ONLY` / `add_grounded()` in `gen_fe.py` | built; works in the simulator, **needs your test** |
| 4 | Forward Jump, back jump, forward walk, and back walk are all still the default Fightman animations. moves that require jump inputs other than neutral jump shredder kicks do not function. | Only dashes and steps had Paul's clips; jump attacks were not in the spec; letting go of u/f or u/b counted as a sidestep | `REBIND` in `assemble_project.py`, `derived_clips.py` (jump, run loop), `jump_routes()` / `jump_moves()` in `gen_fe.py`. Also crouch, run and sidewalk | built; works in the simulator, **needs your test** |
| 5 | Side step puts Paul into a back-turned crouching position | The clips used were the sidesteps of a back-turned Paul | `REBIND`: `sSTEP_01L/R` | built; works in the simulator, **needs your test** |
| 6 | Moves that transition into stance options do not go into stance. This includes extensions of strings and cancels. String examples: moves that go into backsway when holding back: df1 b and 3,2 b as well as while rising 2,1 b. Cancel examples: ff2,2 b cancel, qcf1+2 b cancel. | Cancels with a direction only were dropped from the spec | `CANCEL_TARGETS`, `FLAG_CANCELS`, `SWAY_FROM` in `build_spec.py`. Also 1+2 (held) f / b, uf+2 d/f, f+1+2 d/f, d+1 d, f,F+2,1 b | built; works in the simulator, **needs your test** |
| 7 | Moves that require holding down forward do not work. Example (df)4 or (df)22 | They are full-crouch moves; crouching used the standing list | `EXTRA_MOVES` in `build_spec.py`, own list for crouch states in `movement_routes()` | built; works in the simulator, **needs your test** |
| 8 | "Blue Spark" moves do not have the blue spark and regular versions, just the blue spark versions. Examples: ff21 has a blue spark version and a regular version with different animations, frames, and damage. Demoman does more damage if the input for the last part of the string is at the right time it does more damage and a I think a different voiceline is played. All "blue spark" moves literally show a blue spark. Moves with "perfect input" windows are common after tekken 4. Sometimes they have a special sound or effect but paul has the basic "blue spark and twinkly sound effect". | The ordinary versions sit behind hidden in-between moves; every window was widened | `PERFECT`, `EXACT` in `build_spec.py` (windows as in the game); `perfect_effect()` in `gen_fe.py`, `extra_audio.py`. The twinkle is synthesized and the voice line is a guess (`PERFECT_VOICE`) | built; works in the simulator, **needs your test** |
| 9 | Start Paul's win quote earlier, and make it randomly change between the shorter voicelines. Currently it only says "No pain, no gain" | 2.3 s of silence at the start of the file, one line only | `extra_audio.py` trims three short lines, `round_states` in `mechanics_paul.json` lists them; starts on frame 1, the match clock picks the line | built; works in the simulator, **needs your test** |
| 10 | Wrecking Ball doesn't do its full animation, just the first hit into a knockdown. | Demolition Ball (Heat Smash, 2+3 in Heat) stopped after hit 1: the game goes on by itself. Wrecking Ball (ub+2) itself played fully, but its held version was missing | `state_frames` + `next` in `mechanics_paul.json`; `CHARGED` in `build_spec.py` for held ub+2 and f+1+2 | built; works in the simulator, **needs your test** |

Found on the way and fixed: 1+2 came out in 15 frames instead of 28 (the release now waits for the game's frame 16).

| # | Bound rules (from `tekken_system_plan.md`, 1b) | Status |
|---|---|---|
| B1 | One bound per combo: used only when a bound really happens, so a db+2 opener keeps it and d+1+2 spends it; back again with the next combo | built; works in the simulator, **needs your test** |
| B2 | Bound rebuilt from the user's Tekken 6 video: slam onto the shoulders, legs up, about 1.4 s to flat (Tekken 8 animation). Baseline: after a bound, dash up d+4,2,1+2 connects (db+2, b+1,2 and d+1+2). Hits after the bound pop lower and drift less, so combos don't carry to the ring edge from round start | needs your test |

### System mechanics (from `tekken_system_plan.md`, phase 1)

| # | What | Status |
|---|---|---|
| G1 | Neutral guard: Paul blocks highs and mids when idle or walking back, lows when crouching; walking or dashing forward, attacks, steps and stances don't block. The dummy only guards when it holds back or crouches, so it stays open for combos. FightMan's own strings (not the dummy's) can still break through on the second hit | needs your test |
| G2 | Tracking: homing moves (f+3, f+4, SWA.4, DPD.1, held ub+2, 1+3, 2+4) and qcf+3 catch steps both ways, b+3 nearly always; 3, ws1,2 and DPD.4 track well; every other move loses to a step that is about 14-18 frames old when it connects. Paul's f,F+4 and uf+2 are the most linear; f+1+4 has no tracking (turning made it miss). Not possible per side in the engine: 3 and b+3 catch steps to both sides, on Wavu to one | needs your test |
| G3 | Combo damage scaling as in Tekken 8: launcher 100%, then 70/50/40/30% per airborne hit, a further 80% after a wall splat, 80% on an opponent on the floor, grounded strings unscaled. Rounded to the nearest whole point | needs your test |
| G4 | Counter hits do 120% (first hit of a combo) | needs your test |
| G5 | Power crush: b+1+2, db+1+2 and the Rage Art take a high or mid and go on; lows and throws beat them. Missing: grey health, Heat Burst's armour. The original FightMan's lows are absorbed too | needs your test |
| G6 | Throws miss a crouching opponent (Paul and dummy) | needs your test |
| G7 | Low parry: d/f within 20 frames before a low hits puts the attacker in the bound, which uses up the combo's bound. Only Paul has it. Stand-in animation (crouching block): no parry clip in the exports | needs your test; clip needs an export |
| G8 | Throw breaks, 20 frames: 1 or 2 for 1+3 and 2+4, 2 for Chest Crusher and the right throw, 1 for the left throw, df+1+3 and b+1+4, 1+2 for f,F+1+2 and uf+1+2. Paul can break the dummy's throws. Missing: the shorter window on counter hit, the tackle's breaks | needs your test |
| G9 | Rage: all damage +10% at 25% health or less, until the Rage Art is used | needs your test |

### Wall splats

| # | What | Status |
|---|---|---|
| W1 | Knockbacks, launches and air hits splat on a wall (one per combo, damage after it 80%); jabs, single mids and blocked moves don't. Two more hits stay on the wall, the third drops the opponent. d+1+2 and SWA.3,2,1 keep their bound at the wall. The splatted opponent can't use wakeup options: they get up by themselves (engine rule) | needs your test in the cage |

### Long-term tasks
| # | Request (user's words) | Status |
|---|---|---|
| L1 | Delegate an agent to review all universal system mechanics for tekken 8 and the tekken bound system and figure out what is missing. Prepare a plan to implement any missing components and any requirements needed from me. | done: `tekken_system_plan.md`; section 5 lists the decisions for the user |
| L2 | I have a copy of tekken tag tournament 2 for a better example of how bounds work if necessary. | not needed to start; `tekken_system_plan.md` section 5 lists seven useful recordings |
| L3 | As part of the long-term vision of the project I want to have 'system mechanics and required moves' templates for importing new characters, adjusting the way the mechanics work for balancing, and so the generic and required 'tekken character' attributes are easily replicated. | designed in `tekken_system_plan.md` section 6, not built |
| L4 | Is there a pre-made stage with walls for testing? If not how hard would it be to create a basic "UFC Cage" style arena with Katsuhiro Harada's face (Former creative lead for Tekken) as on the mat from one of his publicly available? | answered: FightingEngine ships only `TrappedUnderIce` (walls about 30 m out). Built: `07_test/stages/TestCage/stage.json`, eight walls 4 m from the centre, own emblem on the mat (not a photo of a real person). Needs your test |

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
