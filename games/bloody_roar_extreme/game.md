# Bloody Roar Extreme: sources, formats and tools

State: investigated only (27 December 2026), nothing ported. Marks: **P** proven from the bytes, **L** likely, **?** unknown.
**To extract a fighter: `EXTRACT.md`** (one command, for people and for AI).
Pictures, meshes and the full report: `01_extract/raw/bloody_roar_extreme/alice_investigation/` (local only).

## The game
- Bloody Roar Extreme, **Xbox**, Europe. The user's folder says GameCube, but the ISO has `MICROSOFT*XBOX*MEDIA` at 0x18310000 and no GameCube
  header: little-endian data, `default.xbe`, and Dolphin can't run it (xemu can). HAL "sysdolphin" library (P).
- 60 fps data: key times are whole 1/60 s (P). Whether the European disc plays at 50 Hz: ?. Full health: 200 (P).
- 3D, one against one. Buttons: Punch, Kick, Beast, Guard.

## Where the data is
| What | File or folder | Format | Tool (`tools/`) | State |
|---|---|---|---|---|
| Disc listing, extraction | the ISO | Xbox file system | `bre_disc.py` | works |
| Model, skeleton, weights | `eng/chr/<name>/0000.dat` human, `0010` beast, `0100`, `0110` second costume | HSD archive, Xbox vertex buffers | `bre_model.py` (reader: `bre_hsd.py`) | works |
| Animations | `<name>/0000.mot`, shared `cmn/0000.mot` | X-axis direction and twist per key, 16-bit truncated floats; applied on top of the rest pose | `bre_clips.py` | works; the few size tracks (type 0x22) are left out |
| Hand and face poses | joints exist, no tracks in `.mot` | ? | | unknown |
| Textures | inside `.dat` | DXT1; swizzled 32-bit, 16-bit 4444, L8 and 8-bit with palette | `bre_model.py` | works |
| Voice | `<name>/3000.xwb` | XACT wave bank v3, 16-bit mono PCM, 32 kHz | `bre_voice.py` | works |
| Moves: active frames, level, limb | `<name>/0000.seq` | bytecode; flag names are in `default.xbe` | `bre_moves.py` (`--show N` prints a script) | partly: check moves with several hits by hand |
| Health, attack and defence per form | same file | list at the start of the script | `bre_stats.py` | works for all 17 |
| Links between moves | same file | command inputs and string lists | `bre_moves.py` | all of Alice's lists read; windows L |
| Throws (both fighters) | clips from 286 | victim's half not traced | | unknown |

`extract_character.py` runs all steps; `bre_preview.py` draws pictures for checking; `open_in_blender.py` shows model and clips in Blender.
Nothing in a fighter's own files is encrypted or compressed.

### Format notes that cost time
- Vertex layout follows a bit mask (GX attribute numbers), so vertex size differs between pieces: never assume 36 or 40 bytes.
  With tangents (bit 25) the texture coordinates come before the normal, otherwise after it.
- Some fighters hang most of the mesh on other joints than the root. Those vertices are in that joint's own space.
- `02x0.dat` (six fighters) are big-endian GameCube leftovers. The outline shell is the first mesh object of a model, dark and without texture;
  its color varies, and small black pieces elsewhere belong to the body.
- A texture's alpha channel is transparency only if bits 20-23 of its flags are set; otherwise it is something else (probably shine).
- A string list whose start value has bit 0x4000 set has several start moves; the low byte is their number.

## Space and scale
- Y up, faces +Z, +X is the fighter's left, X runs along each limb. 0.1 m per unit is an assumption (Alice: 1.68 m).
- `*.jcv` maps role numbers to joints; roles 0 and 1 carry travel and hip height. Constraint-driven twist joints need merging or baking.

## Frame data
- Active frames, level and limb come from the game's own scripts (P). Power is damage/stun (P, from the program). Rules and formulas: `system_mechanics.md`. Push and launch come from one more value per move (P; formulas read by hand).
- Frames count from 1; checked against the Mizuumi wiki, whose pages the user saved in `Reference Material/Bloody Roar Extreme/` (local only, don't copy them into the repo).

## Rules
Light and heavy guard, beast gauge, Hyper Beast, damage and stun: `system_mechanics.md`.
