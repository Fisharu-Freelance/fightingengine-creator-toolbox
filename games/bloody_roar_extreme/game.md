# Bloody Roar Extreme: sources, formats and tools

Alice is ported (`characters/alice/`). Marks: **P** proven from the bytes, **L** likely, **?** unknown.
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
| Which move says what | `0000.seq` step `24 17 0b 00 nn 02`; list number -> sound per fighter in `default.xbe` (file 0x9a95cc: 17 pointers in alphabetical order, from 0x9a9614 each fighter's first sound) | the step before says who speaks: `24 07 08 08` human, `24 07 07 08` beast | `bre_voice.py --calls` | works, the list fits the number of sounds of all 17 fighters. Not found: which sounds the program plays for pain and knockout |
| Sounds of hits, swings, steps | `eng/game/3000.xwb` | same bank, version 2, Xbox ADPCM, 48 sounds (`3001.xwb` = announcer, `cmn/3000.xwb` = menus) | `bre_voice.py --effects` | works. Calls: step `24 17 kind 00 number`; kind 0 = file number, 1 being hit, 2 swing (0 small to 2 big), 5 dash, 8 step, 9 fall. Which files the program picks for kinds 1 to 9 was not read: chosen by sound and order, in the recipe's `effects` |
| Moves: active frames, level, limb | `<name>/0000.seq` | bytecode; flag names are in `default.xbe` | `bre_moves.py` (`--show N` prints a script) | partly: check moves with several hits by hand |
| Health, attack and defence per form | same file | list at the start of the script | `bre_stats.py` | works for all 17 |
| Inputs, links between moves | same file; the basic attacks are fixed in the program | command inputs and string lists. **They count attacks from 0: add 144** | `bre_moves.py` | works for all 17: `input`, `press_until`, `next_starts` |
| Throws (both fighters) | same `.seq` and `.mot` | action of the victim = the thrower's + 80, clip usually + 32, in the **thrower's** file | `bre_moves.py` (`throws.csv`), `throws.png` | works for all 17 |

**Names and inputs of the other fighters' command moves:** `characters/*.md` in the user's folder `Bloody_Roar_Extreme_Markdown_Reference` (local only, by ChatGPT from an Xbox guide).
Good for naming moves; Cronos has no list. Inputs, damage and frames come from `inputs.csv` and `moves.csv`.

`extract_character.py` runs all steps; `bre_preview.py` draws pictures for checking; `open_in_blender.py` shows model and clips in Blender.
Nothing in a fighter's own files is encrypted or compressed.

### Format notes that cost time
- Vertex layout follows a bit mask (GX attribute numbers), so vertex size differs between pieces: never assume 36 or 40 bytes.
  With tangents (bit 25) the texture coordinates come before the normal, otherwise after it.
- Some fighters hang most of the mesh on other joints than the root. Those vertices are in that joint's own space.
- `02x0.dat` (six fighters) are big-endian GameCube leftovers. The first mesh object of a model, dark and without texture, is its shadow model (rough, partly inside the body), not a cartoon outline; the tools call it "outline";
  its color varies, and small black pieces elsewhere belong to the body.
- A texture's alpha channel is transparency only if bits 20-23 of its flags are set; otherwise it is something else (probably shine).
- Which button gives which basic attack is the same for all fighters (program, 3aae0): attack 144 + 0 for P, 16 for K, 32 for B, plus 0 neutral, 1 forward,
  2 back, 3 down, 4 down-forward, 5 down-back, 6 dash, 7 run, 10 lying, 11 back turned, 12 back turned and crouching. 192-194: P, K, B near a downed opponent.
- Frames in a script count from the last step, so waits before it must be added (second hit of 8K: 12+2+11 waits + 1 = frame 26; fits the wiki).
- `2407 00 08` / `2407 01 08` leaves out the next step for a human / a beast: two `power` steps in a row are human and beast, not two hits.
- Movement (action: clip human / beast): 1 idle 0 / 200, 2 walk forward 1 / 201, 3 walk back 2 / 202, 4 dash 3, 6 run 4 and 6, 7 back dash 7, 10-12 crouch 14, 16, 15,
  13-14 crouch walk 17, 18, 16-18 lie down 24, 25, 23, 19 jump 48, 50, 51, 30-31 sidestep 28 and 214-216, 64-69 hit reactions `cmn` 64-82.
- A string list whose start value has bit 0x4000 set has several start moves; the low byte is their number.

## Space and scale
- Y up, faces +Z, +X is the fighter's left, X runs along each limb. 0.1 m per unit is an assumption (Alice: 1.68 m).
- `*.jcv` maps role numbers to joints; roles 0 and 1 carry travel and hip height. Constraint-driven twist joints need merging or baking.

## Frame data
- Active frames, level and limb come from the game's own scripts (P). Power is damage/stun (P, from the program). Rules and formulas: `system_mechanics.md`. Push and launch come from one more value per move (P; formulas read by hand).
- Frames count from 1; checked against the Mizuumi wiki, whose pages the user saved in `Reference Material/Bloody Roar Extreme/` (local only, don't copy them into the repo).

## Tool handoff

[make_table.py](tools/make_table.py) writes five tables in the character folder (here, `characters/alice/`).
The [bre_system.py](tools/bre_system.py) docstring names four as inputs to the build.

| File or recipe field | Role in the build |
|---|---|
| `moves.csv` | Move IDs, inputs, active frames and flags, including `command` and `g` for cancels |
| `strings.csv` | `after`, `input` and `move` link attacks. Counting from frame 1, `until` is the last frame for the button and `starts` is when the next move begins |
| `throws.csv` | Throw data for the builder |
| `voices.csv` | Voice calls for the builder |
| `effects.csv` | Output of `make_table.py`. The builder docstring does not specify whether it reads this file |
| `recipe.json` / `sheet.system` | Set to `games/bloody_roar_extreme/tools/bre_system.py` so `05_generate/tools/build_character.py` calls the game's builder |
| `recipe.json` / `sheet.bre` | Game-specific settings read by `bre_system.py` |

[Section 6](system_mechanics.md#6-movement-falling-stage) counts `press_until` and `next_starts` from the end of the active frames.
The exact conversion to `until` and `starts` is unverified here.

## Checks

Run both commands from the repository root.

[check_moves.py](tools/check_moves.py) needs a built Alice and the FightingEngine simulator.
It reports which moves and strings the inputs produce at a distance. Add `--hit 0.9` to check damage and opponent reactions in the simulator.

```sh
python games/bloody_roar_extreme/tools/check_moves.py characters/alice/recipe.json
```

[compare_wiki.py](tools/compare_wiki.py) needs Alice's move table and a local copy of her wiki frame data as a Markdown table.
Replace `<page>.md` with the saved page path. The report lists discrepancies, moves found on only one side and wiki notes.

```sh
python games/bloody_roar_extreme/tools/compare_wiki.py characters/alice/moves.csv "<page>.md"
```

## Rules
Light and heavy guard, beast gauge, Hyper Beast, damage and stun: `system_mechanics.md`.
