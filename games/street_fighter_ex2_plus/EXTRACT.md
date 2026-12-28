# Get a fighter's data out of Street Fighter EX2 Plus

For people who do not program. Use a disc image of **your own disc** (USA, `.bin` with 2352-byte sectors). The tools only read it.
The results are the game's data: keep them on your PC, they don't belong in the public repository (`01_extract/raw/` is ignored by git).

You need **Blender** (its Python runs the tools). No packages needed. In PowerShell, in the project's folder:

```powershell
$py = (Get-ChildItem "$env:ProgramFiles\Blender Foundation\Blender *\*\python\bin\python.exe" | Select-Object -Last 1).FullName
$image = "D:\path\to\Street Fighter EX2 Plus (USA).bin"
& $py games\street_fighter_ex2_plus\tools\ex2_extract.py $image 01_extract\raw\street_fighter_ex2_plus\skullomania 06
```

**You should see** (a few seconds): `voice: 22 of 22 sounds`, `win: 6 of 6`, `shared: 33 of 33`, `199 motions, 3901 poses`, `83 attack windows in 58 motions`.

| Result | Where |
|---|---|
| Voice in the fight, after a win, shared hits and whiffs; list with rate and length | `sounds/*.wav`, `sounds/index.csv` |
| Skeleton, motions and their list | `skeleton.json`, `clips/m_<number>.json`, `clips/index.csv` |
| Attack windows with frames, damage, blocking | `moves/moves.csv` |
| The copied game files | `disc/` |

Then listen to the sounds once and write what each one is beside it in `index.csv`: the game has no names for them.

## Another fighter
Replace `06` (Skullomania). Numbers seen in the program: 00 Kairi, 01 Hokuto, 02 Nanase, 03 D. Dark, 04 Pullum, 05 Sharon, 07 Shadowgeist, 08 Jack, 09 Guile,
0A Dhalsim, 0B Garuda, 0C Ryu, 0D Ken, 0E Chun-Li, 0F Zangief, 10 Blanka, 11 Vega. Only 06 was run; move names are filled in for 06 only.

## One step at a time
`ex2_sound.py`, `ex2_motion.py` and `ex2_moves.py` print their own help when started without arguments. They read the `disc` folder that the first step made.
The disc reader is `games/fighter_maker/tools/fm_disc.py` (`list` shows all 384 files).
