# Get a fighter out of KOF: Maximum Impact

For people who do not program. You copy a few commands, wait about five minutes, and look at some pictures.
An AI assistant can run the same commands.

Use a disc image of **your own disc**. The tools only read it. Keep the results on your computer: do not upload or share them.

## What you need
- Windows, **FightingEngine** (it brings Python with numpy and Pillow) and this project's folder.
- A disc image (`.iso`) of the **USA PlayStation 2** version. Other versions are not tested.
- About 80 MB of free space for each fighter.

## Step 1: open PowerShell and set the names
Press the Windows key, type `powershell`, press Enter. Copy these lines one at a time. Change the text between the quotes in lines 2 to 5 to your own places.
```powershell
$py = (Get-ChildItem "$env:LOCALAPPDATA\Programs\FightingEngine\*\Runtime\python\python.exe" | Select-Object -Last 1).FullName
$tools = "C:\path\to\this project\games\kof_maximum_impact\tools"
$iso = "D:\path\to\your game.iso"
$out = "C:\path\to\this project\01_extract\raw\kof_maximum_impact\terry"
$rules = "C:\path\to\this project\characters\terry\pieces.json"
Test-Path $py, $tools, $iso
```
**You should see** `True` three times.

## Step 2: look at the disc
```powershell
& $py "$tools\kofmi_disc.py" list $iso
```
**You should see** `volume KOFMAX, 14 files` and their names. A fighter's code has two letters: Terry is `te`. The last command of this page lists all of them.

## Step 3: extract
```powershell
& $py "$tools\kofmi_extract.py" $iso $out te --pieces $rules
```
**You should see** `done` after each step. Tested with Terry only. Other fighters: if the `kofmi_pieces.py` steps fail, leave out `--pieces $rules`.

| Folder or file | Contains |
|---|---|
| `costume1_moving.glb`, `costume2_moving.glb` | **complete models; hair and jacket have their own bones** |
| `costume1_full.glb`, `costume2_full.glb` | complete models; hair and jacket cannot move |
| `costume1_colour1.glb` and so on | fight models; cap, hair and the lower jacket are missing |
| `clips_moving/` | animations with moving hair and jacket, one file each: `te_195.json` is animation 195. They look along X; after making them run `python games/kof_maximum_impact/tools/kofmi_turn.py <the folder clips_moving>` once, or every punch goes to the side. Then, after `kofmi_table.py`, `python games/kof_maximum_impact/tools/kofmi_chain.py <character folder> <the folder clips_moving> te`: chained attacks and hit reactions start where the fighter stands |
| `clips/` | the same without hair and jacket |
| `moves/` | tables, open them with a spreadsheet program |
| `voice_japanese/` | **Japanese** voice and move sounds |
| `voice/` | **English** voice and move sounds |
| `preview/` | pictures for checking |

## Step 4: check by eye
| Open | Look for |
|---|---|
| `preview/models.png` | every costume from four sides, no holes, no floating hands |
| `preview/clips.png` | natural poses, feet on the floor |
| `voice_japanese/` | play two or three sounds |

A closer look at single moves (Rising Tackle and Power Dunk). The picture goes to `preview/`:
```powershell
& $py "$tools\kofmi_preview.py" $out --clip te_287 te_282
```

## Step 5: hair, cap and jacket
The game calculates their motion while you play. The tool does the same calculation and writes it into the animations. Look at the result:
```powershell
& $py "$tools\kofmi_preview.py" $out --model costume1_moving --clip te_000 te_007 te_287 te_162
```
**You should see** idle, walk, Rising Tackle and a fall, with a ponytail that swings.

To change the motion, open `pieces.json` with a text editor, change a number, save, and run:
```powershell
& $py "$tools\kofmi_pieces.py" clips $out $rules
```
| Number | Effect |
|---|---|
| `spring` | higher = hair returns more slowly to its shape |
| `fall` | weight of the jacket |
| `keep_speed` | higher = swings longer (0 to 1) |
| `max_turn` | **ours**, not from the game: most degrees a joint turns in one frame, so hair does not snap. 0 = off |
| `pitch`, `yaw` | how far a joint may bend, up/down and sideways |
| `body`, `radius` | size of the body that hair and jacket cannot enter |
| `loops` | clips that repeat, and the speed of the fighter during them (forward, side) |

To get the game's own numbers back, delete `pieces.json` and run:
```powershell
& $py "$tools\kofmi_pieces.py" rules $iso te $rules
```

## The tables
`moves.csv`, one row per hit. Columns that need a word:
| Column | Meaning |
|---|---|
| `anim`, `input` | animation number, input. No input: only reachable by a chain |
| `start`, `end`, `total` | first and last frame that hits, whole length |
| `level` | `any`, `overhead`, `low`, `unblockable` |
| `push`, `meter` | pushback in cm, power gained |
| `guard_damage` | 10 = one point of the guard gauge |
| `reaction` | number of the reaction |
| `hits_with` | body parts that hit |
| `invincible`, `guard_point` | frames and body parts |
| `cancel`, `chains` | when it can be cancelled, and into which chain animations |

`chains.csv`: from, input, time window, next animation. `inputs.csv`: motions. `states.csv`: movement and reactions.

Which voice file belongs to which animation (the columns are explained at the top of the tool):
```powershell
& $py "$tools\kofmi_voices.py" $iso te "$out\moves\voices.csv"
```

Waves, geysers and other attacks that hit through an effect: `moves\effects.csv` lists when they start and their numbers (one of them is the row in `moves\attack_rows.csv` with damage and reaction). Pictures and hit sizes:
```powershell
& $py "$tools\kofmi_effects.py" $iso "$out\effects" te
```
**You should see** `4 hit shapes and the textures written`. `shapes.csv`: centimetres, first and last frame, size at the start and at the end. The recipe's list `kof.shots` puts them together; its fields are explained in `kofmi_system.py`, `shoot()`.

All 20 fighters' tables, with the anti-air list:
```powershell
& $py "$tools\kofmi_moves.py" $iso "$out\..\all_moves" all
```

## Stages
```powershell
& $py "$tools\kofmi_stage.py" $iso "$out\..\stages" st01a st07a st11a
```
Without names: every stage file. Result: a GLB per stage (one mesh per piece, metres) and a folder of its textures. a, b, c are variants of the same place. 1 forest bridge, 2 show stage, 3 arena, 4 parking lot, 5 gothic gate, 6 machine hall, 7 container harbour, 8 court under the railway, 9 golden theatre, 10 park, 11 shopping street, 12-13 warehouse fights with crowd, 14 red temple stage; 15 and up hold next to nothing.
Skies and floors are partly missing: some textures lie in other files.
