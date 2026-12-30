# Stage 1: Extract
One job: get the character's files out of the game, unchanged.

**Inputs:** `characters/<name>/intake.md`, `games/<game>/game.md` (tools and export settings).

**Optional source check** from the project root

```powershell
python pipeline.py diagnose "D:\My Games\Content"
python pipeline.py diagnose "D:\Disc images\Game (PS2).iso"
```

Leave the source in place. The check reads filenames and filesystem metadata recursively,
without opening archives, copying files, running extractors or uploading anything.
It reports likely formats and platforms, checks matching IoStore files and looks for
suggested tools on PATH. A portable tool outside PATH can still be used manually.
Names are clues only. An ISO alone cannot identify the console, and several formats
use the PAK extension. Verify the game version and runtime in the game's guide.
Exit 0 means the scan finished, even with missing tools. Invalid inputs exit 2.

**Process**
1. The user exports the files with the tools named in `game.md`, into `raw/<game>/<name>/`. Keep the folder structure of the export.
2. `python build_manifest.py raw/<game>/<name>` lists and sorts them (mesh, anim, texture, material, audio, data, ui).
   It knows the file types of Unreal exports best; add another game's types to `EXT_TYPES`.
3. Read `missing.md`.

Never write into the game's folder. Extraction may use user-supplied access or decryption material locally; do not store or commit that material.

**Outputs:** `raw/<game>/<name>/` with `manifest.json` and `missing.md` (local only).

**Check:** body mesh, skeleton, animations, textures and sound are present, or `game.md` says where else they come from.

## Practice without game files
From the repository root, run `python -B -m unittest discover -s 07_test/unit -p test_glb_import.py -v`.
The `test_intake_to_spec` example writes intake notes, a three-joint rig, a motion and one CSV move
in a temporary folder. It checks two manifest runs, normalizes the motion and checks the resulting
61-frame move with the move-table reader. Python removes the folder afterward.

Expect missing animation, texture and audio warnings in the temporary report. The manifest counts
both GLBs as meshes and the CSV as other. The motion is inside a GLB, and the example omits
geometry, textures and sound. It stops before Blender or editor import.
