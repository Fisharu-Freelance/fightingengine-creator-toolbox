# Get a fighter out of KOF: Maximum Impact

For people who do not program. You copy a few commands, wait about two minutes, and look at some pictures.
An AI assistant can run the same commands.

Use a disc image of **your own disc**. The tools only read it. Keep the results on your computer: do not upload or share them.

## What you need
- Windows, **FightingEngine** (it brings Python with numpy and Pillow) and this project's folder.
- A disc image (`.iso`) of the **USA PlayStation 2** version. Other versions are not tested.
- About 50 MB of free space for each fighter.

## Step 1: open PowerShell and set the names
Press the Windows key, type `powershell`, press Enter. Copy these lines one at a time. Change the text between the quotes in lines 2 to 4 to your own places.
```powershell
$py = (Get-ChildItem "$env:LOCALAPPDATA\Programs\FightingEngine\*\Runtime\python\python.exe" | Select-Object -Last 1).FullName
$tools = "C:\path\to\this project\games\kof_maximum_impact\tools"
$iso = "D:\path\to\your game.iso"
$out = "C:\path\to\this project\01_extract\raw\kof_maximum_impact\terry"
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
& $py "$tools\kofmi_extract.py" $iso $out te
```
**You should see** `done` after each step. Tested with Terry only.

| Folder or file | Contains |
|---|---|
| `costume1_full.glb`, `costume2_full.glb` | complete models with cap or hair |
| `costume1_colour1.glb` and so on | fight models; cap, hair and the lower jacket are missing |
| `clips/` | animations, one file each: `te_195.json` is animation 195 |
| `moves/` | tables, open them with a spreadsheet program |
| `voice/`, `voice_japanese/` | sounds |
| `preview/` | pictures for checking |

## Step 4: check by eye
| Open | Look for |
|---|---|
| `preview/models.png` | every costume from four sides, no holes, no floating hands |
| `preview/clips.png` | natural poses, feet on the floor |
| `voice/` | play two or three sounds |

A closer look at single moves (Rising Tackle and Power Dunk). The picture goes to `preview/`:
```powershell
& $py "$tools\kofmi_preview.py" $out --clip te_287 te_282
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

All 20 fighters' tables, with the anti-air list:
```powershell
& $py "$tools\kofmi_moves.py" $iso "$out\..\all_moves" all
```
