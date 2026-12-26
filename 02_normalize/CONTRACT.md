# Stage 2 — Normalize
**Input:** stage 1 manifest. **Output:** `normalized/`: `model.glb` (mesh+skeleton+weights), `textures/*.png`, `audio/*.wav` (16-bit PCM), `anims/*.glb` or Blender actions at 60 fps, `data/*.json`.
Tools: custom NUD/NUT/BONE parsers, texconv, vgmstream, ffmpeg/SoX.
**Gate:** model opens in Blender with correct scale/orientation and weights; every texture referenced; WAVs are 16-bit PCM.
