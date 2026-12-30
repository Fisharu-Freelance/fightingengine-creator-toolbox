# Stage 1: Extract
One job: get the character's files out of the game, unchanged.

**Inputs:** `characters/<name>/intake.md`, `games/<game>/game.md` (tools and export settings).

**Process**
1. The user exports the files with the tools named in `game.md`, into `raw/<game>/<name>/`. Keep the folder structure of the export.
2. `python build_manifest.py raw/<game>/<name>` lists and sorts them (mesh, anim, texture, material, audio, data, ui).
   It knows the file types of Unreal exports best; add another game's types to `EXT_TYPES`.
3. Read `missing.md`.

Never write into the game's folder. Extraction may use user-supplied access or decryption material locally; do not store or commit that material.

**Outputs:** `raw/<game>/<name>/` with `manifest.json` and `missing.md` (local only).

**Check:** body mesh, skeleton, animations, textures and sound are present, or `game.md` says where else they come from.
