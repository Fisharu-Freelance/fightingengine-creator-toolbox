# Tekken 8: sources, formats and tools

Filled in from the work on Paul. Nothing here has been tried on another fighter yet. Data facts and fixes: `knowledge.md`. Fighting rules: `system_mechanics.md`.

## The game
- PC (Steam), Unreal Engine 5, internal project name "Polaris". 3D, one against one, 60 fps, health 190 (since v3.02.01).
- Four attack buttons: 1 left punch, 2 right punch, 3 left kick, 4 right kick. Directions u, d, f, b; `ws` while rising, `FC` full crouch. Notation as on the Wavu wiki.
- Installed at `C:\Program Files (x86)\Steam\steamapps\common\TEKKEN 8` by default.

## Models, textures, sound (Unreal paks)
- Archives (.pak/.utoc/.ucas) are encrypted. The user sets up FModel and its key; this pipeline supplies none.
- FModel: UE version `GAME_UE5_LATEST`; mappings made by FModel from `Polaris-Win64-Shipping.exe`.
- Each fighter has a three-letter code (Paul `grf`). Under `Polaris/Content/Character/Item/`: `model/unique/<code>/full_body|face|face_hair|hair/`,
  `shared/unique_body/<code>/` (skin). One skeleton for all: `shared/skeleton/SKT_CH_base_msl`. Use the `_msl` meshes, not `_prp`.
- UI: `UI/Rep_Texture/CS_*` (character select), `HUD_Character_*`. Sound: `Sound/Character/<CODE>/`, Wwise `.wem`, converted with vgmstream.
- Common hit sounds are not in a fighter's folder; they need their own export (not done yet).
- Cloth is tinted from a grayscale texture and an ID map: `02_normalize/tools/bake_textures.py`.

## Animations and moveset (not in the Unreal paks)
- Stored in `TEKKEN 8\Polaris\Content\Binary\pak\tkdata.bin` (~2 GB, Bandai custom archive, AES-encrypted + zstd).
  The pipeline does NOT decrypt it.
- Tool: UMIN's Polaris_TKDataModEditor (copy in `Reference Material\Polaris_TKDataModEditor.zip`; no license file — private use only).
  Its extractor reads a fighter's data from the running game (offline, Practice mode, that fighter as P1) and saves
  `<root>/TK8_<Chara>/moveset.motbin`, `.anmbin`, `.stllstb`, `.mvl`.
- `.anmbin` = 6 animation pools (Fullbody, Hand, Facial, Swing, Camera, Extra); each animation is a FlatBuffers "PANM" record:
  per-bone scale / quaternion / position (cm), stored as frame-by-frame, static, or bit-packed keyframes.
  Move i's fullbody animation = moveList[0][i] hash → pool entry.
- Readers: `tk8anim.py` (port of the editor's PanmParser) and `export_*.py` in `02_normalize/tools`; `04_blender/tools/tk8_anim_import.py` puts the clips in Blender.
  Known gap: root-motion bones with indicator 0x34/0x38 are skipped by the editor's parser too.
- `.motbin` = moves, cancels, hit reactions, requirements → source for `character_spec.json` (stage 3).

## Extraction (user runs FModel)
Export into `01_extract/raw/tekken8/<name>/`, keeping FModel's folder structure:
| What | FModel export setting |
|---|---|
| Skeletal mesh (body, head, hair, default outfit) | Mesh format: **ActorX (psk)** or glTF 2.0; include LODs = LOD0 only |
| Skeleton | exported with the mesh |
| Animations (AnimSequence) | **ActorX (psa)** — import with DarklightGames' PSK/PSA Blender add-on |
| Textures | PNG |
| Materials | JSON (property dump) — used to rebuild Principled materials |
| Audio (Wwise .wem/.bnk) | raw export; convert with vgmstream, names via wwiser |
| Movelist / frame data tables | JSON property dump of any DataTable/DataAsset found |
| UI (portrait, select icon, Heat/Rage icons) | PNG |
| Common battle sounds: `Polaris/Content/Sound/BattleCom` | right click, Export Folder, Audio; then `05_generate/tools/tekken_sounds.py <that folder>` |

## Where the working files are
| What | Path |
|---|---|
| Raw move and animation data | `01_extract/raw/tekken8/<name>/TK8_<NAME>/moveset.motbin`, `.anmbin`, `.mvl` |
| Move names (hashes) | `Reference Material/Polaris_TKDataModEditor/Polaris_TKDataModEditor/data/kamui-hashes/data.json` |
| Readers | `02_normalize/tools/` and `03_spec/tools/`: `tk8motbin` (not in the public repository), `tk8anim`, `tk8mvl`, `tk8movelist_map` |
| Look at one move's links | `03_spec/tools/dump_cancels.py` |
| Spec from game data and wiki | `03_spec/tools/build_spec.py`, then always `add_cancel_timing.py`, `add_crush.py` and `add_push.py` |
| Export single clips by name | `02_normalize/tools/export_named.py`; throw pairs `export_throws.py` |
| Shared Tekken rules in the build | `05_generate/tools/tekken_*.py`; training opponent `build_dummy.py` |

## Frame data
[Wavu wiki](https://wavu.wiki), e.g. [Paul's move list](https://wavu.wiki/t/Paul_movelist). A level in capitals (L, M) also hits a lying opponent. Start-up `i15` = hits on frame 15.
**Combos, punishers, guaranteed follow-ups per character:** Applay's Tekken 8 Library, a tab for each of the characters, by a combo expert. Read it live, don't copy it into the project (the author's wish):
`python 03_spec/tools/read_tech_sheet.py` lists the characters, `... Paul` prints a tab. Write the combos into `characters/<name>/combos.json` and run `07_test/tools/find_combo.py` on it: it finds the timing and says which step drops.
Notation: `T!` tornado, `~B` hold back (Paul: back sway), `( )` those hits are blocked or miss, `CH` counter hit, `ws` while rising, `FC` crouching.
A summary of a long wiki page can be wrong: check a number on the page itself before relying on it.
