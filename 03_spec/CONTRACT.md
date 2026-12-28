# Stage 3: Character spec
One job: write the character down in the one format every game shares.

**Inputs:** stage 2's move data, the game's frame-data source (`game.md`). Format: `_shared/spec_format.md`.

**Process**
1. A builder per game reads the move data and writes the spec. Tekken 8: `tools/build_spec.py`, then always `tools/add_cancel_timing.py` and `tools/add_crush.py` (crouching and jumping frames) and `tools/add_push.py` (pushback).
2. Fill in reactions for normal hit, counter hit and airborne hit separately.
3. Every value has a source (game data, wiki, measured). Never invent frame data: leave null and note it.

**Outputs:** the spec and the clip list. Paul's are `character_spec.json` and `clips.json`; name the next character's `<name>_spec.json`, `<name>_clips.json`.

**Check:** no move without clip, start-up and level; every link leads to a state that exists. There is no schema check; the linter of stage 5 finds the rest.
