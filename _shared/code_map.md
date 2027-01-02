# Code map: what is general and what belongs to a game

The documents are split by game; **the code is not yet**. The next game shows what really has to change, so nothing is
split in advance.

| Tool | Belongs to | Note |
|---|---|---|
| `pipeline.py`, `pipeline.cmd` | any | Steps, their state and commands. Steps: `_shared/steps.json`, Paul `games/tekken8/steps.json`; paths: `characters/<name>/recipe.json` |
| `pipeline.py prototype <name>` | any | Starts `_shared/prototyper/picker_server.py` against the real indexed clips or tracked sample data |
| `games/fighter_maker/tools/` | Fighter Maker (PlayStation) | Extraction from the disc image; guide `EXTRACT.md`. Needs Pillow in Blender's Python; previews use `bre_preview.py` |
| `games/street_fighter_ex2_plus/tools/` | Street Fighter EX2 Plus (PlayStation) | Voice, shared sounds, motions and move data of a fighter; guide `EXTRACT.md` |
| `games/kof_maximum_impact/tools/` | KOF: Maximum Impact (PlayStation 2) | Extraction from the disc image; guide `EXTRACT.md`; `kofmi_extract.py` runs all steps, `kofmi_pieces.py` = moving hair and cloth, `kofmi_voices.py` = which move says what. Tested in full for Terry only |
| `games/bloody_roar_extreme/tools/` | Bloody Roar Extreme (Xbox) | Extraction from the disc image; guide `EXTRACT.md` |
| `01_extract/build_manifest.py` | any | Sorts by file type; knows Unreal/FModel types best |
| `02_normalize/tools/uemodel.py` | Unreal games | Skeleton from FModel's `.uemodel` |
| `02_normalize/tools/` `export_*`, `stance_follow`, `bake_textures`, `build_movelist` | Tekken 8 | Stage-2 exporters and normalization helpers; Tekken readers are in `games/tekken8/adapter/` |
| `games/tekken8/adapter/` | Tekken 8 | Canonical `tk8*` and `wavu_compare` readers; stage 2 and 3 callers load them from here. |
| `03_spec/tools/` (all) | Tekken 8 | `stance_follow` differs from stage 2. After `build_spec.py` always `add_cancel_timing.py`, `add_crush.py` (crouch and jump frames) and `add_push.py` (pushback) |
| `games/tekken8/adapter/tk8_anim_import.py`, `tk8_weights.py` | Tekken 8 | Bone names, helper bones |
| `04_blender/tools/build_model.py` | any | Parts -> one Blender file. `"weights": "tk8"` adds Tekken's helper bone rules |
| `04_blender/tools/make_pack.py`, `import_pack.py` | any | The add-on's FE tab and the editor's New Character Sheet as commands |
| `04_blender/tools/preview_motions.py` | any | Pictures of borrowed motions on the model, with the engine's own solver |
| `04_blender/tools/build_cage.py` | any | Builds the first-party Test Cage fixture used by `07_test/tools/simulate.py --stage cage` |
| `04_blender/tools/build_dojo.py` | any | Test stage with breakable walls and a ledge; layout at the top of the file |
| `04_blender/tools/stage_designs.py`, `build_stage.py`, `stage_brief.py`, `stage_brief_robot.py` | any | Five stages as data with prompts for a 3D generator; builder with stand-ins; page for people; page with one prompt per stage to paste. How: `_shared/stages.md` |
| `_shared/fairness/` | any | Fisharu Fairness System: factor per game, settings, check |
| `07_test/tools/qa_package.py`, `make_match_pack.py` | any | `.\pipeline qa <number>`: folder for testers; fighters and stages at the top of the second |
| `05_generate/tools/assemble_project.py` | mostly any | `REBIND` names Tekken's movement clips |
| `05_generate/tools/add_clips.py` | mostly any | Clip JSON -> engine poses; skeleton file given as an argument |
| `05_generate/tools/gen_fe.py` | **mixed** | Reading a spec, writing states, lint: any. Constants near the top and the movement tables: Tekken and Paul |
| `07_test/tools/submit.py`, `check_submission.py` | every game | Pull requests from testers; refuses game files and personal data ([owner's page](../WORKFLOW.md)) |
| `07_test/tools/pairings.py` | every game | Every fighter against every other: jab, mid, low, throw. Before each QA package |
| `05_generate/tools/ui_theme.py` | every game | Themes: title, logo, fonts, bars (`pipeline ui`); see [ui_customisation.md](ui_customisation.md) |
| `games/virtua_fighter_4_evolution/tools/vf4_disc.py` | Virtua Fighter 4 Evolution | Lists and unpacks the disc, the CVM containers included; see `games/virtua_fighter_4_evolution/format.md` |
| `games/mugen/tools/mugen_read.py` | MUGEN | A character's commands, states, hits, animations, sprites and sounds as overview or JSON; see `games/mugen/format.md` |
| `games/project_justice/tools/pj_read.py` | Project Justice | Reads the disc: files, move names, picture of a fighter; see `games/project_justice/format.md` |
| `games/project_justice/tools/pj_moves.py` | Project Justice | A fighter's commands, cancels, hits, throws and chain attacks, as a table or JSON |
| `games/project_justice/tools/pj_extract.py` | Project Justice | One fighter into models (6 colours), skeleton, clips, textures, `moves.json`. Extra parts of a new fighter must be sorted first (`EXTRA`) |
| `games/project_justice/tools/pj_stage.py`, `pj_spectator.py`, `pj_roof_pictures.py` | Project Justice | The ten stages as GLB and textures; a fighter as an animated onlooker; the four pictures of our SchoolRoof |
| `games/kof_maximum_impact/tools/kofmi_stage.py`, `games/bloody_roar_extreme/tools/bre_stage.py` | KOF MI, Bloody Roar Extreme | Stages as GLB and textures (Bloody Roar: only parts); both write with `_shared/tools/static_glb.py` |
| `games/project_justice/tools/pj_table.py` | Project Justice | First move table from `moves.json`: normals and cancels, the striking limb measured from the motion, the game's blend baked into the clips |
| `05_generate/tools/rules_2d.py` | every game | Columns `rules`, `level`, `freeze` or setting `rules_2d`: ground, line, air, super freeze; see [2d_style_moves.md](2d_style_moves.md) |
| `_shared/tools/backup.py` | every game | Second copy of the project on another drive, old versions kept by date; `pipeline backup` |
| `05_generate/tools/motions.py` | every game | Setting `motions`: own poses for the engine's movement, hit, fall, get-up and round states |
| `05_generate/tools/throws.py` | every game | Setting `throws`: own throws and catching supers |
| `05_generate/tools/supers.py` | every game | Settings `power` and `supers`: power gauge and prices |
| `05_generate/tools/voices.py` | every game | Setting `voice`: own voice and sounds |
| `games/project_justice/tools/pj_sound.py` | Project Justice | A fighter's voices as .wav |
| `05_generate/tools/combo_limit.py` | every game | Setting `limits`: a move that works only so often per combo |
| `05_generate/tools/held.py` | every game | A thing in the hand (glb) that is only seen in some frames; also as a command. Written by Sonnet through Hermes, tested with Donald's fry |
| `05_generate/tools/chain_weapon.py` | every game | A chain made in code: hangs from a hand, shoots out in chosen attacks. Settings: block `chain` under `sheet` in the recipe (Zaki's is the example) |
| `_shared/tools/hermes_jobs.py` | optional | Hands reading and research jobs to free or cheap Hermes models, stops at a set share of the month |
| `_shared/tools/remake_table.py` | any | Writes `characters/<name>/remake.md` after every build: sources, exact files with counts, settings, move tables |
| `05_generate/tools/build_dummy.py --free` | any | Training Dummy from FightingEngine's sample fighter alone, no game files |
| `05_generate/tools/shots.py` | every game | Column `shot` (thrown things, several per move), settings `bombs` and `air_jump`; see [2d_style_moves.md](2d_style_moves.md) |
| `05_generate/tools/anti_air.py` | every game | Settings `anti_air` and `jumps_2d`; see [anti_air.md](anti_air.md) |
| `05_generate/tools/tekken_damage.py`, `tekken_defence.py` | 3D fighters | Method is general, numbers come from the mechanics file. The parry assumes d/f |
| `05_generate/tools/tekken_wall.py`, `tekken_tornado.py`, `tekken_tailspin.py`, `tekken_launch.py`, `tekken_floor.py`, `tekken_recovery.py` | Tekken 8 | Clips, inputs and timing; the engine technique can be reused |
| `05_generate/tools/derived_clips.py`, `extra_audio.py`, `rebuild_paul.py` | Paul | |
| `05_generate/tools/tekken_heat.py`, `tekken_input.py` | Tekken 8 | Heat rules, recoverable health; early input after block and hit |
| `05_generate/tools/build_character.py` | any | First version from a move table; borrows the rest |
| `05_generate/tools/merge_form.py` | any | Puts a second form (transformation) into a built project |
| `05_generate/tools/tekken_run.py` | Tekken 8 | Attacks out of a long run, jump attack off a wall, jump tween |
| `05_generate/tools/tekken_sounds.py` | Tekken | Mixes the game's hit, block, counter, grab, fall and wall sounds and puts them on every move |
| `07_test/tools/measure_clean_hits.py` | Tekken 8 | Finds the distances for `clean_hits` |
| `games/kof_maximum_impact/tools/kofmi_system.py`, `kofmi_table.py` | KOF: Maximum Impact | Rules of that game on a built fighter, and the tables they read. `kofmi_chain.py`: chained attacks and reactions start where the fighter stands. `kofmi_effects.py`: pictures, hit sizes and models of waves and geysers; `cards()` and `ring()` make a flame model for any fighter |
| `games/bloody_roar_extreme/tools/bre_system.py`, `make_table.py`, `check_moves.py`, `compare_wiki.py` | Bloody Roar Extreme | All rules of that game on a built character; move tables from the extraction; plays every move; compares `moves.csv` with a saved wiki page. Crush frames: `characters/<name>/body_frames.csv` |
| `05_generate/tools/fit_body.py` | any | FightMan's hit and hurt shapes on another skeleton; floor points measured on the model's skin |
| `05_generate/tools/build_dummy.py` | Tekken 8 | Training opponent; `add_basics()` is also what `build_character.py` borrows from |
| `05_generate/tools/heat_chain.py`, `05_generate/art/heat_chain.png` | Tekken 8 | The Heat sign; the PNG may be replaced. Reads a PNG without extra libraries, also useful for other fighters |
| `05_generate/tools/training_drills.py` | Tekken dummy | It attacks by itself: 12 defence drills, one row each in `DRILLS` |
| `05_generate/tools/make_dummy.py`, `make_sound_bank.py` | any | Dummy from a built project; sound list |
| `06_mechanics/mechanics_paul.json` | Paul | Holds Tekken's shared numbers too. `heat_moves`: Heat versions of moves; `charged_copies`: held versions the game's list lacks |
| `07_test/tools/checklist.py` | any | `.\pipeline checklist`: shows `characters/<name>/test_checklist.html` and saves the marks in `test_results.json` |
| `07_test/tools/simulate.py` | any | Its button names are 1-4 |
| `03_spec/tools/read_tech_sheet.py` | Tekken 8 | Reads a character's tab of Applay's Tekken 8 Library from the web |
| `07_test/tools/find_combo.py` | any | Timing of combos from a guide; list in `characters/<name>/combos.json` |
| `04_blender/tools/portrait.py`, `05_generate/tools/portraits.py` | any | Character select pictures from the fighter's own model and poses (`characters/portraits.json`); the builds put them in |
| `04_blender/tools/paint_detail.py` | any with normal maps | Paints folds and muscles from normal maps into the colour textures |
| `05_generate/tools/select_frames.py` | any | Repairs the select screen of a match pack with more than seven portraits |
| `07_test/players_guide/` | the six fighters of QA 3 | Player's Guide as PDF: `guide_text.py` (words), `build_guide.py`, `layout.py`, `copy_form.py` (form for writing the words by hand) |
| `_shared/tools/items.py` | any | `pipeline items`: open items anybody can take, from `_shared/open_items.json` |
| `_shared/TICKETS.md` | any | Simple project ticket tracker: priorities, statuses, acceptance conditions and completed work |
| `07_test/tools/check_system.py` | any (Windows) | `pipeline system`: hardware, number of engines, test plan, time per area |
| `07_test/tools/regression.py` | **mixed** | The runner: any. Built-in cases include Paul, Alice and Terry. The runner also reads `characters/<name>/tests.txt` for fighters with a recipe and a built sheet |

## What a second game will run into
1. **Fixed file names.** Paul uses `03_spec/character_spec.json` and `03_spec/clips.json`. Put each new character's files under
   its own name (`03_spec/<name>_spec.json`, `03_spec/<name>_clips.json`, `06_mechanics/mechanics_<name>.json`) and pass them to the tools. Regression uses one shared `07_test/baseline.txt`.
2. **Paul's names in `gen_fe.py`:** the sound bank `paul:`, `PERFECT_VOICE`, state names such as `p_pl_...` in `MOVEMENT_EXTRA`, `MOVE_LIST_FROM`, `STANCE_*`, `MOTION_ATTACKS`.
3. **`DAMAGE_SCALE = 100/190`** in `gen_fe.py` is only the dummy's; Paul and table-built fighters get theirs from the Fairness System.
4. **Four attack buttons** named LP, RP, LK, RK. A six-button game needs its own table in the spec, `gen_fe.py` and `simulate.py`.
5. **Movement:** hold back or neutral to guard, sidesteps, d/f parry and Tekken's dashes are built in. A game with a guard button, no sidestep or chain jumps needs other rules.
6. **`state_text()` in `gen_fe.py` adds Tekken combo rules by default** (tornado, wall routes). `"combo_rules": false` on a state leaves them out, as the dummy does.

The order for splitting the code without changing Paul is in [FightingEngine mapping, section 4.4](../games/tekken8/fightingengine_mapping.md#44-migration-without-changing-paul).
