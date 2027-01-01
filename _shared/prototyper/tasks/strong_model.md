# Tasks 6 to 9: for a stronger model
Not for a cheap or small local model: mistakes here do not show in a test, or they touch the engine and the other fighters.

## 6. Review and real run
Read the five files against FORMATS.md and the task sheets, `check.py all`, then with Paul's real data (stays on this computer):

    python _shared/prototyper/clip_index.py _shared/prototyper/source_paul.json -o 01_extract/raw/prototyper/clips.json

Look at every suggestion of the six trial slots by hand. A silly one is a fault in `slots.json` or in the `sections` of `source_paul.json`: change it there, not in the code.
The limits in `warn` are first guesses: compare them with the built fighters.

## 7. Pictures
A loop per clip, `01_extract/raw/prototyper/pictures/<id>.webp`, about 256 px, from the side, all on the same body, at 60 frames a second or an even share of it. The body is the
owner's open question in the concept; the trial can use Paul's own model.
Start: `games/tekken8/adapter/tk8_anim_import.py` (Tekken's clips on a skeleton), `preview_motions.py` (camera). First only the clips suggested for the six slots.
Look at every one: facing right, feet on the floor, the hit on the frame the index says. `reach` and travel can be measured in the same run.

## 8. Command and guide
`pipeline prototype <name>` starts the page, `characters/<name>/prototype.json` is the place to save, plus lines in `_shared/by_hand.md` and `_shared/code_map.md`. Regression afterwards.

**Then stop:** the owner picks six moves for a fighter and says whether this way of choosing feels right.

## 9. Build
`prototype.json` -> `characters/<name>/moves.csv` and `recipe.json` -> `build_character.py`. Needs CT-008. Clips of another skeleton need the motion library
(`games/fighter_maker/prototyping.md`, section 5). `tune` is applied here: moving the hit frame means playing the clip faster or slower up to the hit.
