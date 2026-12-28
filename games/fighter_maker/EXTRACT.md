# Get a fighter out of Fighter Maker

For people who do not program. Use a disc image of **your own disc** (USA version, `.bin` with 2352-byte sectors). The tools only read it.

You need **Blender** (its Python runs the tools) with the package Pillow in it. Once, in PowerShell:

```powershell
$py = (Get-ChildItem "$env:ProgramFiles\Blender Foundation\Blender *\*\python\bin\python.exe" | Select-Object -Last 1).FullName
& $py -m pip install --user pillow
```

FightingEngine's own Python should work too (it has numpy and Pillow), but that was not tried.

## Everything at once (about one minute)
In the project's folder:

```powershell
$image = "D:\path\to\Fighter Maker (USA) (Track 1).bin"
& $py games\fighter_maker\tools\fm_extract.py $image SKULLO skullomania 01_extract\raw\fighter_maker
```

**You should see** `Model: costume 1: 848 triangles`, `basic: 21 clips; strike: 34 clips`, `34 strikes, 4 throws`, `46 sounds`.
Then open `01_extract\raw\fighter_maker\skullomania\preview\contact_sheet.png`.

| Result | Where |
|---|---|
| Models, one a costume; hand shapes | `skullo_c1.glb`, `skullo_c2.glb`, `skullo_c1_hands.glb` |
| Skeleton, textures | `skullo_skeleton.json`, `textures/` |
| Animations and their list | `clips/*.json`, `clips/index.csv` |
| Moves | `moves/moves.csv`, `throws.csv`, `pipeline_moves.csv` (draft for `characters/<name>/moves.csv`) |
| Sounds | `sounds/sound_<number>.wav` |

## Another fighter
The other fighters have one name for the moves and another for the body. Write both as `STYLE=BODY`, for example `"KARATE=SKULLO"`:
style = the part after `D_` in `disc\DAGEKI`, body = a file name in `disc\FIGURE0`. Any style works on any body. Which body belongs to
which style was not worked out. 
Tested: the moves and motions of 20 of the 21 styles can be read (JUNK lacks files). Of the bodies only a few (7 of 42 files, among them
both of Skullomania) can be read so far: the others also have untextured and softly lit faces (types 0x20, 0x34, 0x3c), which
`read_tmd` in `fm_model.py` does not know yet and reports. Only SKULLO was taken out completely and looked at.

## One step at a time
Each tool prints its own help when started without arguments: `fm_disc.py` (files of the disc), `fm_aoz.py` (archives), `fm_model.py`,
`fm_motion.py`, `fm_moves.py`, `fm_sound.py`, `fm_preview.py`. A single motion as a picture:

```powershell
& $py games\fighter_maker\tools\fm_preview.py 01_extract\raw\fighter_maker\skullomania --clip strike_21_skullo_dive
```
