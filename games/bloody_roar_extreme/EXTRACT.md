# Get a fighter out of Bloody Roar Extreme

For people who do not program. You copy a few commands, wait one to three minutes, and look at some pictures.
An AI assistant can run the same commands; it needs nothing extra.

Use a disc image of **your own disc**. This project gives you none and does not help you find one.

The tools only read the disc image. They never change it.

## What you need
- Windows.
- **FightingEngine**, installed. It brings the program that runs the tools (Python 3 with the packages numpy and Pillow).
  You do not install anything else.
- This project's folder on your computer.
- A disc image (`.iso`, about 7.8 GB) of the **Xbox** version. A GameCube image does not work. Tested with the European disc only.
- About 100 MB of free space for each fighter.
- Optional: **Blender**, to turn the model around and play the animations.

## Step 1: open PowerShell and set three names
Press the Windows key, type `powershell`, press Enter. A window for typing commands opens.

Copy the lines below into it, one at a time, and press Enter after each. Change the text between the quotes in the
second and third line to your own places. Tip: in the File Explorer, right-click a file or folder and choose
**Copy as path**.

```powershell
$py = (Get-ChildItem "$env:LOCALAPPDATA\Programs\FightingEngine\*\Runtime\python\python.exe" | Select-Object -Last 1).FullName
$tools = "C:\path\to\this project\games\bloody_roar_extreme\tools"
$iso = "D:\path\to\your game.iso"
$out = "$HOME\Documents\BloodyRoar"
```

`$out` is where the results go. Keep it outside this project and outside the folder of your disc image.
If you close the window, do step 1 again.

Check it:

```powershell
& $py --version
Test-Path "$tools\extract_character.py", $iso
```

**You should see** `Python 3.` and some numbers, then `True` two times. `False` means that a path is wrong.

## Step 2: see which fighters are on the disc (a few seconds)
```powershell
& $py "$tools\bre_disc.py" list $iso
```

**You should see**
```
Xbox disc image of Bloody Roar Extreme. 5608 files, languages: eng, fre, ger, ita, spa
Fighter codes: ali bak bus chr fan gad gan jen koh lon mar she stu uli ura xio yug
```
Every fighter has a code of three letters. `ali` is Alice. Not sure who a code is? Extract it and look at the pictures.

## Step 3: extract one fighter (one to three minutes)
```powershell
& $py "$tools\extract_character.py" $iso ali $out
```

**You should see** six numbered lines, `1/6` to `6/6`, and at the end `Done in ... seconds`. The pictures (`6/6`) take the longest.
No line should say `FAILED`.

## Step 4: check the result by eye (five minutes)
```powershell
explorer "$out\ali"
```

1. Open `SUMMARY.txt`. It lists what was written, what was skipped and why. Under `FAILED` it should say `nothing`.
2. Open the folder `preview` and compare:

| Picture | Good | Bad |
|---|---|---|
| `model_...png` | whole body, arms out to the sides, face and clothes look right | holes, long spikes, wrong colors, parts in the wrong place |
| `clips_human.png`, `clips_beast.png` | natural poses, feet on the ground when standing | twisted arms, body in pieces or lying in the floor |
| `attacks_human.png`, `attacks_beast.png` | in the two middle pictures the arm or leg is out, or nearly out | the blow is clearly over, or has not begun |
| `throws.png` | in the second to fourth picture the two fighters touch each other | they are far apart, or look the wrong way |

3. Play a few files from the folder `voice`.
4. Open `moves\moves.csv` in a spreadsheet program. Rows with text in the last column, `check`, need a look by hand.

## Step 5 (optional): look at it in Blender
Change the version number in the first line to yours.

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $blender --python "$tools\open_in_blender.py" -- "$out\ali" human_costume1 ali_0000 ali_0144
```

**You should see** the fighter in the last pose you named. Press the space bar to play. After the folder come the model name
and any number of clip names (the file names in `clips_human` or `clips_beast`, without `.json`).

To see just the model, open Blender and choose File > Import > glTF 2.0, then a `.glb` file.

## What you get
| File or folder | What it is |
|---|---|
| `human_costume1.glb`, `beast_costume1.glb`, `..._costume2.glb` | 3D models with bones, weights and textures. "Weights" say which bones move which part of the skin. |
| `..._skeleton.json` | the same bones, as the pipeline reads them |
| `textures/` | the pictures on the model, as PNG |
| `clips_human/`, `clips_beast/` | animations, 60 frames a second. `ali_...` are the fighter's own, `cmn_...` are shared by all fighters |
| `voice/` | WAV sounds |
| `moves/moves.csv` | every attack: input, animation, level (high, middle, low), frames in which it can hit, power |
| `moves/inputs.csv`, `moves/strings.csv` | special inputs, and which move follows which, with the timing |
| `moves/throws.csv` | throws: the animation of the thrower and of the one who is thrown |
| `moves/voices.csv` | which move calls which voice file, at which frame, for which form |
| `raw/` | the untouched game files. The tools need them if you repeat a step |

Directions use the number pad: `6` forward, `4` back, `8` up, `2` down. `P` punch, `K` kick, `B` beast, `G` guard.

## Run one step alone
Add `--help` to any tool to see how it works. Examples:

```powershell
& $py "$tools\bre_model.py"   "$out\ali\raw\ali\0000.dat" "$out\test" --outline
& $py "$tools\bre_clips.py"   "$out\ali\raw\ali\0000.mot" "$out\ali\raw\ali\0000.dat" "$out\test" --only 0 144
& $py "$tools\bre_voice.py"   "$out\ali\raw\ali\3000.xwb" "$out\test" --calls GAME.iso "$out\ali\raw\ali\0000.seq"
& $py "$tools\bre_moves.py"   "$out\ali\raw\ali\0000.seq" "$out\test"
& $py "$tools\bre_preview.py" "$out\ali" --clip ali_0144
```

`--outline` also writes the dark, rough shell in the file. It is the game's shadow model; a fighter does not need it.

## Common problems
| You see | Do this |
|---|---|
| `The expression after '&' ... was not valid` | `$py` is empty. Do step 1 again. If it stays empty, FightingEngine is not installed in its usual place: put the full path of its `python.exe` into `$py`. |
| `can't open file` | `$tools` is wrong. It must end in `games\bloody_roar_extreme\tools`. |
| `disc image not found` | `$iso` is wrong. Use **Copy as path**. |
| `this is a GameCube disc image` | You need the Xbox version. |
| `this is not a plain Xbox disc image but ...` | The file is packed or from another console. Unpack ZIP, 7z or RAR first. |
| `no Xbox file system found` | Wrong game console, or a damaged copy. |
| `unknown fighter code` | Choose one from the list in the message. |
| `is not empty` | You have already extracted this fighter there. Choose another `$out`, or add `--replace` at the end of the command. This writes over the old results. |
| `the output folder is inside the folder of the disc image` | Choose another `$out`. This protects your image. |
| `no permission to open or write` | Close the file in your spreadsheet program, then repeat with `--replace`. |
| A line says `FAILED` | The other parts are still good. Copy the line into a problem report. Do not attach game files. |
| `SKIPPED` lists `leftover GameCube model` | Normal for some fighters. The Xbox game cannot use that file either. |

## What still needs a person, or is not solved
| Topic | State |
|---|---|
| Hands and faces | The bones are there, but the animations do not move them. You have to pose the hands yourself. |
| Throws | Solved: `throws.csv`. The victim's animation lies in the thrower's file. Both start from the thrower's place; a victim that faces the thrower has to be turned around. Not known: which input leads to the few rows without one. |
| Push and launch height | `push` and `launch_m` (height/distance in metres) in `moves.csv`, calculated from the program's formulas. Not measured in the running game. |
| Cancels | `cancel` in `moves.csv`: `command` = into a command move on the first frame after the active frames, `G` = stopped with G before it can hit. |
| Health and damage | `power` is damage/stun, full health is 200. Attack and defence per form: `bre_stats.py raw\ali\0000.seq`. Formulas: `system_mechanics.md`. |
| Attacks with several hits | Solved: one entry in `active` and in `power` for each hit. `*gauge` means that the power grows with the beast gauge. A few moves have another version, for example in the air; `check` says so. |
| `power_beast` | Filled in when a move is stronger as a beast. |
| First frame | Counts from 1; fits the start-up frames of the wiki. |
| Timing in `strings.csv` | Solved, read from the program: `press_until` = last frame of the move before in which the button counts (`end` = no limit), `next_starts` = first frame in which the next move comes out. It also works when the move misses. The freeze on a hit doesn't count. Empty when several moves can start the string. |
| Shine and reflections | Many pieces have a second or third texture layer. Only the first one is used, so metal looks duller than in the game. |
| Glowing bits | A few fighters have small pieces without a texture, colored by their corners. They are left out; `SUMMARY.txt` names them. |
| Helper bones, hair and cloth | The game moves some bones by rules while it runs. In our animations they keep still. |
| Movement between two stored poses | We draw a straight line between them. It looks right, but is not proven. |
| Size | We assume 1 game unit = 10 cm. Alice is then 1.68 m tall. |

## For the next stage of the pipeline
Make the move tables first: `python games/bloody_roar_extreme/tools/make_table.py <extracted folder> characters/<name>`. Then go on with `_shared/by_hand.md`; `.\pipeline new alice bloody_roar_extreme` starts it. In `recipe.json`:
- `parts`: `human_costume1.glb`; `skeleton`: `human_costume1_skeleton.json`; `clips`: the folder `clips_human`
- `height`: 1.68 for Alice; `root_scale`: 1.0 in the block `model`, 0.01 in the block `sheet`

The Blender step was tried with Alice and all 343 clips of her human form; the steps after it were not. The move table needs `start`, `end` and `level`
from `moves\moves.csv`.

The clip files have the same structure as those in `02_normalize`, with these differences:
- Bone names are ours, for example `R_UpperArm`. The game only has numbers. `Role_...` is a bone with a number but no known job;
  `Joint_...` is one that the animations never move.
- A clip has exactly as many samples as frames. The other game's clips have one more.
- `hand_events` is always empty. There is one extra value, `blend`: the frames for blending into the clip.
- Clips are written for costume 1. Costume 2 can have slightly different bones.
- `add_clips.py` alone multiplies travel by 1.04, which fits another fighter. `build_model.py` uses `root_scale` from the recipe instead.

## Stages (only partly)
`bre_stage.py GAME.iso OUTPUT_FOLDER` tries the ten stages in `eng/stg`. Only parts of 4 and 7 come out: the others use a rigid kind of mesh piece `bre_model.py` cannot read yet ("unknown kind").
