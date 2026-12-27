# FightingEngine Character Creation Pipeline

Turns a fighter from an existing game into a FightingEngine (0.1.0) character.
Built so a smaller model can run **one stage at a time**: each stage folder has a
`CONTRACT.md` with its inputs, outputs, steps and a gate. Don't start a stage until
the previous stage's gate passes.

| Stage | Folder | Produces |
|---|---|---|
| 0 | `00_intake/` | Character intake file (game, platform, engine, sources, mechanics) |
| 1 | `01_extract/` | `raw/` files + `manifest.json` |
| 2 | `02_normalize/` | glTF/FBX model, PNG textures, 16-bit PCM WAV, 60 fps clips, JSON data |
| 3 | `03_spec/` | `character_spec.json` (engine-neutral; the single source of truth) |
| 4 | `04_blender/` | Clean model on the ORIGINAL skeleton, mapped with the FE add-on, editor folder |
| 5 | `05_generate/` | `.fedef/.festate/.fecmd/.feanim`, attacks, reactions, `bank.json` |
| 6 | `06_mechanics/` | Game systems as gauges, variables, shared rules, power bar |
| 7 | `07_test/` | Validation results, frame-data check, exported match pack |

## Before you debug
Read `KNOWLEDGE.md` (symptom → cause → fix, engine facts) and the character's `07_test/<character>_open_items.md`.
Rebuild Paul with `05_generate/tools/rebuild_paul.py`, and his training opponent (a copy of FightMan with Tekken floor options)
with `05_generate/tools/build_dummy.py`. New edits are collected and tracked in `07_test/paul_edit_list.md`; run
`07_test/tools/regression.py` before and after a batch to see what else changed.

## Hard rules (from the FightingEngine docs)
- Engine runs at **60 fps**. Files use **meters** (editor shows cm).
- `frame` in `[Sound]`, `[Effect]`, `[Event]`, `[Projectile]` counts from **0**; most other fields count from **1**.
- Never write the same field twice in a section. Numbered sections (`[Hit 1]`, `[Sound 1]`...) start at 1 with no gaps.
- Blender add-on ("FightingEngine Rig & Reactions"): Blender 4.0+, Windows. Required bone roles: pelvis, head, spine/chest,
  upper arm, forearm, hand, thigh, shin, foot (both sides). Height 1.2–2.6 m. T pose (<15° arms) or A pose (25–65°).
- Before saving from Blender: apply mirrored scale, remove shape keys and modifiers, bake constraints/drivers/NLA,
  plain Principled materials, ≤16 weights per vertex. `T_Pose` / `A_Pose` are reserved clip names.
- Facial and weapon motion don't transfer. Audio must be 16-bit PCM WAV.
- MUGEN-style data can't be pasted in: port **one move at a time**.

## What this repository contains
Pipeline code, stage contracts, docs (`KNOWLEDGE.md`, open items), the Paul spec and mechanics JSON. It does **not**
contain any game assets (models, textures, audio, animation data, .blend files), FightingEngine files, or third-party
tools; `.gitignore` keeps them out. To run the pipeline you need your own legal copy of the game and the tools named in
`00_intake/` and each stage's `CONTRACT.md`. Scripts find the pipeline folder from their own location and FightingEngine at
`%LOCALAPPDATA%\Programs\FightingEngine\0.1.0`; set `FE_DIR` (and `PAUL_IMPORT_PROJECT`) if yours differ.

Frame data and move names referenced in `03_spec/` come from the Wavu wiki (https://wavu.wiki) and the game's own move
data. TEKKEN is a trademark of Bandai Namco Entertainment; this project is unofficial and not affiliated with it.

## License
Original code and documentation: MIT (see `LICENSE`). The license does not cover game data or names derived from
TEKKEN 8 (move names, frame timings in `03_spec/`), nor Wavu wiki content, which stay with their owners.

## Rights
Extracted game assets are for private testing only. Don't share a match pack that contains them.
