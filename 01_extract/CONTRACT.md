# Stage 1 — Extract (Unreal Engine games via FModel)
**Input:** intake file. **Output:** `raw/<game>/<character>/` + `manifest.json` (path, size, sha1, type).

1. The user opens the game in FModel (keys configured by the user) and exports the character's assets
   with the settings in the intake file into `01_extract/raw/<game>/<character>/`. Keep FModel's folder structure.
2. Run `python build_manifest.py raw/<game>/<character>` to list every exported file and classify it
   (mesh, anim, texture, material, audio, data, ui). It writes `manifest.json` and `missing.md` next to the raw folder.
3. Check `missing.md`: body mesh, skeleton, animations, textures and audio must all be present.

Never write into the game install folder. Extracted assets are for private testing only.

**Gate:** `missing.md` says "Nothing missing".
