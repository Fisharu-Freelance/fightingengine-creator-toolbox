# Fighter Maker knowledge: data facts and symptom → cause → fix

Only what comes from this game. Engine facts go in `KNOWLEDGE.md`. Formats: `game.md`.

## Data facts
- Slot 0 of the K file is not a table of base poses but the stance, a loop of 5 poses. The base poses that motions start and end in are
  the first poses of slots 0, 1, 2, 16 and 17.
- Travel and turn count from the **entry step**. Moves done with the back to the opponent (Backfist, Scorpion Needle, Turn Low Spin Kick)
  have a half turn in the entry step.
- The disc has no voice or sound file for a single fighter. All fighters share 46 sounds.
- Costume 2 has the same model; only the picture's palettes differ.

## Symptom → fix log
| Symptom | Cause | Fix (where) |
|---|---|---|
| Every motion ends with the same travel | the exit step was looked up with the high bits of the *last* pose number; those are 0 | use the first number's bits for both steps (`fm_motion.py`, `Motions`) |
| Later motions are garbage | 88 poses a block assumed | 87 (`PER_BLOCK`) |
| Fighter faces away in turning moves | turn not counted from the entry step | `sample()` subtracts the first key |
| In-between poses slightly off | easing taken for sine curves | they are t*t and 1-(1-t)*(1-t) (`CURVES`) |
| Get-up clips start from a standing pose | the entry pose was ignored | entry step bits 21-23 (`Step`) |
| Texture tool stops with a size error | the picture is 252 lines high, the palettes lie below it | `atlas()` fills only those lines |
| `No module named PIL` | Blender's Python comes without Pillow | `EXTRACT.md`, first commands. With `python -I` it is not found (user folder) |
| Extracted .DA files are empty | they are music on track 2 | `fm_disc.py` skips them |
