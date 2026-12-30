# Stage 2: Normalize
One job: turn the game's formats into plain ones.

**Inputs:** stage 1's files, `games/<game>/game.md`. Reference: clip format in `_shared/spec_format.md`.

**Process**
1. Model: mesh, original skeleton and weights in a file Blender opens.
2. Textures as PNG, sound as 16-bit PCM WAV.
3. Clips: one JSON per clip at 60 fps. Convert other frame rates. Start with four clips (see `_shared/new_character.md`, section 3).
4. Move data as JSON or something else the stage 3 builder reads.

Readers are per game: name them after it (`tk8*` = Tekken 8). A game's formats and quirks go in `games/<game>/`.

**Outputs:** `anim_*/` and other data folders (local only), readers in `tools/`.

**Check:** the model opens in Blender with the right size, direction and weights; the first clips play right on it, hands included; every texture is there.
