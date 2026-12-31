# Do it by hand, without an AI assistant

For a person who can copy commands into a window and use a spreadsheet, but does not program. An assistant uses the same steps.
The result is a **reasonable first version**: your fighter's model and own moves, playable in the FightingEngine editor, with everything
you don't have yet borrowed. Fine-tuning comes afterwards, by playing.

## Plan an import without AI

From the project root in PowerShell, list games, read a card and check your local source.
Replace the example path with your own.

```powershell
python pipeline.py route
python pipeline.py route fighter_maker
python pipeline.py import fighter_maker "D:\My discs\Track 1.bin"
```

Both commands are read-only. The planner checks names and metadata, prints tool hints
and shows manual steps. It never opens the image, extracts files or uploads anything.
You can inspect, extract, decrypt and use your own authorized game files locally.
Keep game files, keys, credentials and extracted proprietary assets out of Git and public submissions.

- **0** means the catalogue printed or a verified sample route is available. Check the
  release, track, fighter and required Python environment yourself. Names cannot prove
  identity or tool readiness. Read the linked guide, replace example paths, then run
  one line at a time. Paste the same path without quotes at the source prompt.
  Check outputs and stop on errors or a failed card check.
- **1** means blocked. A partial card can describe useful individual steps. Stop at its
  stated limit. For missing routes follow [new-game onboarding](qa4_creator_toolbox_import.md#new-game-onboarding).
- **2** means invalid usage or an inaccessible source.

After extraction, follow [stage 1](../01_extract/CONTRACT.md) for the raw manifest
where applicable. Review missing files and the game's normalization instructions
before continuing with the character recipe below. Editor validation is a separate check.

## What you need
| Program | For |
|---|---|
| FightingEngine 0.1.0 | the engine, its editor and the Python that runs the scripts (the wrapper uses bundled Python. For bare `python` commands you need Python on PATH) |
| Blender 4.4 or newer, with FightingEngine's add-on "Rig & Reactions" | the model |
| Your own copy of the game, and the tools named in `games/<game>/` | the files of the fighter |
| Only Unreal games such as Tekken 8: the Blender add-on UEFormat | reading `.uemodel` files |

## The one command to remember
Open this folder in the File Explorer, click into the address line, type `powershell`, press Enter. Then:

```powershell
.\pipeline
```

It checks your programs and lists the characters. The rest:

| Command | Does |
|---|---|
| `.\pipeline new example_fighter bloody_roar_extreme` | starts a character: makes `characters/example_fighter/` from the template. Alice already exists |
| `.\pipeline status example_fighter` | shows which steps are done and explains the next one |
| `.\pipeline log example_fighter` | shows previous command attempts, newest first |
| `.\pipeline show example_fighter rig` | explains one step |
| `.\pipeline run example_fighter build` | runs one step that is a command |
| `.\pipeline system` | looks at your PC and says how to test on it |

`status` is always the way back in. `x` is done, `~` means one of the inputs is newer than the result, `?` is a step only you can judge. For the project-wide work queue and completed-task history, see [`TICKETS.md`](TICKETS.md).

## The path for any game

These are the default steps in `_shared/steps.json`. A recipe can select another list. Use `status` to check yours.
| Step | Who | What |
|---|---|---|
| `export` | you | get model, textures, animations and frame data out of the game: `games/<game>/EXTRACT.md` or `game.md` |
| `model` | command | one Blender file: all parts on one skeleton, right size, animations |
| `rig` | command | tells the add-on which bone is which, tests motions, makes the folder for the editor. You compare the printed list and look at one picture |
| `import` | command | the editor's own import, with the editor closed |
| `table` | you, in a spreadsheet | one row per move; the command checks it and names mistakes by line |
| `build` | command | the playable project |
| `looks` | command, optional | pictures of the borrowed motions (hits, falls, crouch) on your fighter |
| `dummy` | command, optional | a training dummy with this game's rules |
| `prototype` | separate command, optional | local move-picker; saves `prototype.json` under the selected data folder |
| `play` | command, optional | run a simulator check against the dummy |
| `hand` | you | try it in the editor, write down what is wrong. Tests that repeat by themselves: `characters/<name>/tests.txt` (`new_character.md`) |

**Begin small:** idle, walk, one jab, one launcher. Take these through all steps. Problems with size, bone direction and colors show here.
Then add rows to the table and run `build` again; build time depends on the PC.

### The recipe
`characters/<name>/recipe.json` says where your files are. Open it in Notepad. Write paths with `/`, not `\`. Three blocks:
- `model`: `parts` (.glb or .uemodel, body first), `skeleton`, `height` in metres, `clips` (folders), `out`. More settings, such as textures or
  a bone for the top of the head: first lines of `04_blender/tools/build_model.py`, and Paul's recipe as an example.
- `rig`: `forward` (`-Y` if you see the face in Blender's front view), `pose` (`t_pose` or `a_pose`), `roles` (only body parts the command gets wrong).
- `sheet`: `import` (a name for the raw import), `root_bone` (the bone that moves the fighter over the floor), `project` (the name you want), `moves`, `health` (full health in the game; damage is scaled
  to 100), `movement` (your own idle, walk, dash ...: `{"idle": ["clip name", 80]}`), `fill`, `buttons` (the game's own button names for the table, `{"P": "1"}`),
  and the damage size comes from `_shared/fairness/README.md`.

### The move table
`characters/<name>/moves.csv`, one row per move; keep it as CSV, not as a spreadsheet file. `start` and `end` count frames of 1/60 second. Rows that begin with `#` are ignored. Columns: first lines of `05_generate/tools/build_character.py`.

| input | after | cancel | name | clip | start | end | level | damage | bone | from_bone | reaction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `1` | | | Jab | clip name | 10 | 11 | high | 5 | L_Hand | L_LowerArm | |
| `2` | `1` | 12 | second hit of a string | clip name | 14 | 15 | high | 12 | R_Hand | R_LowerArm | |
| `df+2` | | | Launcher | clip name | 15 | 16 | mid | 13 | R_Hand | R_LowerArm | upper_launch |

Buttons: 1 left punch, 2 right punch, 3 left kick, 4 right kick. Useful reactions: `hit_high`, `hit_mid`, `hit_low`, `upper_launch` (launches),
`far_fly` (knocks away), `slam_front`, `nj_bound`. Get start, end, level and damage from the game's files, a wiki, or by counting frames in a
recording. Don't guess.

### What you don't have is borrowed
| `fill` | Missing moves come from | Needs |
|---|---|---|
| `"paul"` | Paul: launcher, hopkick, two throws, sidestep, getting up with kicks, rolls and techs. FightMan: the rest | Paul's exported files on this computer |
| `"fightman"` | FightMan, on the same four buttons. No throws, and no kicks from the floor | nothing |

If Paul's files are missing, the build says so and uses FightMan. After each build `characters/<name>/borrowed.md` lists everything borrowed.
A row in the table with the same input replaces the borrowed move.

### How the fighter plays
Keep the original buttons. Write them, and every difference, into `characters/<name>/README.md`; the template has the tables.

### Optional: a training dummy for the game
Do this once per game, best with the game's default player 1 character: bring that one in first with a small table (jab, string, low, launcher).
Then run its `dummy` step. The dummy is a copy, so later changes to the fighter don't change it. Its rules are those built into that project.

### Optional: choose moves before building
Run `python pipeline.py prototype <name>`. The local picker uses the real indexed clips when `01_extract/raw/prototyper/clips.json` exists; otherwise it uses the tracked sample clips. Save the picks from the page, then keep the resulting `prototype.json` with the source data. This step chooses moves only; it does not claim that clips have been retargeted or that the fighter has passed editor testing.

## Testing on your PC
Run `.\pipeline system` for an initial plan. Once `Projects\Paul\character.fedef` exists and tests are idle, measure on first use and after hardware changes.

```powershell
.\pipeline system --measure
```

It reads the processor, memory and drives, starts the engine twice to time it, and then prints:
- how many engines run at once (each needs up to 4 GB of memory; too many, and Windows stalls),
- one of three plans: FULL (all tests after each batch), AREA FIRST (only what you touched, all of it before you share), SMALL STEPS (one engine; all of it over night),
- how long each area takes here, and what would help, such as a test copy on an SSD (`.\pipeline system --apply` sets that up).

Measurement saves timings in `07_test/system.json`. `--engines 2` saves a concurrency limit. If the PC is slow while tests run, use `--engines` with a smaller number.
What it cannot judge is how the fighter feels: that is played by hand in the editor, with no tests running.

## Paul from Tekken 8
`.\pipeline status paul` has his own 19 steps, because his moves come from the game's data and not from a table. These steps were checked:
textures, clips, throws, skeleton, spec and Blender model come out the same as the ones he was made with.
Another Tekken 8 fighter: use the path for any game. Take the clips with `02_normalize/tools/export_named.py`; the list of materials in
`bake_textures.py` is Paul's and has to be changed.

## Backup
Extracted game files and your own models are not on GitHub. Keep a second copy on another drive:
1. Once: `.\pipeline backup --to "D:\my backup"` (a new or empty folder; it takes as much room as the project).
2. After that, `.\pipeline backup` copies only what changed. `--check` compares every file.
3. With git: `.\pipeline backup --hook <your clone>` once, then check the pre-push backup output each time. A failed backup still allows the push.

`current` is the project as it is now. Files that were changed or deleted later are in `older/<date>`; delete old dates there by hand if they take too much room. To restore, copy files back.

## When something goes wrong
| You see | Do this |
|---|---|
| `pipeline` is not recognized | type `.\pipeline`, in this folder |
| FightingEngine was not found | installed somewhere else: `$env:FE_DIR = "D:\your\folder"`, then again |
| `recipe.json, line ...` | a comma is missing, or a path has `\` |
| `Correct these first, nothing was built` | mistakes in the move table, with line numbers |
| `exists and was not made by this tool` | another project has that name; choose a new `project` in the recipe |
| the fighter is giant, tiny or lies down | `height` and `root_scale` in the recipe; `forward` in its block `rig` |
| legs swing when the upper body turns | the pelvis is the wrong bone: `rig.roles` in the recipe, then `rig`, `import`, `build` |
| he slides or floats while walking | `root_scale` in the block `sheet` |
| the PC stalls while tests run | `.\pipeline system`, then `.\pipeline system --engines 2` |
| anything in the game itself | the table in `07_test/references/symptoms.md`: what you see, why, what to change |

## What this path does not do
- Game systems (meters, guard rules, transformations): write them down in `games/<game>/system_mechanics.md`, then stage 6, `06_mechanics/CONTRACT.md`. This needs changes in Python scripts.
- Stances, moves from a crouch or while rising, throws of your own, sounds on moves: not in the table. Throws and voices are blocks in the recipe (`new_character.md`).
- The steps marked "you" need eyes. No script can judge whether an elbow bends the right way.
