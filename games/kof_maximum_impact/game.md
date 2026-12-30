# KOF: Maximum Impact: sources, formats and tools

Terry is being ported (`characters/terry/`).

> **Start here — extract Terry**
>
> Follow the [extraction guide](EXTRACT.md) for setup. From `games/kof_maximum_impact/tools/`, run
>
> ```powershell
> python kofmi_extract.py GAME.iso OUTPUT_FOLDER te
> ```
>
> Replace `GAME.iso` with the path to your own US PS2 disc image and `OUTPUT_FOLDER` with the destination folder. Quote paths containing spaces. `te` selects Terry.
>
> Expect `SUMMARY.txt`, animation clips and move tables in the output folder. The extractor continues after failed steps. Check `SUMMARY.txt` for failures before using the results with the [system mechanics](system_mechanics.md).
Marks: **P** proven from the bytes, **L** likely, **?** unknown.

## The game
- PlayStation 2, USA, SLUS-20923, 60 fps (P). RenderWare 3 (P). 3D, one against one. 20 fighters.
- Buttons: LP, HP, LK, HK, and a taunt. L and R sidestep.
- The program keeps the names of its functions and tables (P). Nothing met so far is encrypted.

## Input notation

- `LP` / `HP` mean light / heavy punch. `LK` / `HK` mean light / heavy kick.
- `f` is forward in the direction the fighter faces, `b` is back, `d` is down and `df` is the down-forward diagonal.
- `+` means together. Press `LP+LK` simultaneously or hold down-forward and press light punch for `df+LP`.
- A space separates successive inputs. Tap forward twice for `f f` or back twice for `b b`.

The double-tap interval, tolerance for staggered button presses and early-input buffer duration are unknown.

## Where the data is
| What | File | Format | Tool (`tools/`) | State |
|---|---|---|---|---|
| Disc | the ISO | ISO 9660, `.AFS` and `.pak` archives | `kofmi_disc.py`, `kofmi_pack.py` | works |
| Model, skeleton, weights | fighter's model pak | RenderWare DFF, plain geometry (not the PS2-only form) | `kofmi_model.py` | works |
| Textures | same pak | TXD, 8-bit with palette, swizzled | `kofmi_model.py` | works |
| Animations | fighter's animation pak | RenderWare ANM, 36-byte keys, uncompressed | `kofmi_clips.py` | works |
| Travel | command `move` in the move scripts | cm per frame | `kofmi_clips.py` puts it on the bone Root | works; the feet stand still on the ground |
| Hand and face shapes | `te_rh01`, `te_lh01`, `te_face01` | shape morphs | - | found, not extracted |
| Cap, hair, lower jacket of the fight models | `ITM.AFS`, `<fighter>i_<body part><number>.pak`; which ones a fighter wears: table `DefItmAdrTbl` (5a29a0) | DFF with its own bones | `kofmi_pieces.py` | works for Terry. Other fighters: some kinds of pieces (skirts, aprons, tails) are not supported |
| Motion of the pieces | program, see "Loose pieces" | calculated by the game, no stored animation | `kofmi_pieces.py` | works; not compared with the running game |
| Which move says what | command `snd` in the move scripts, sound list in `se_p..` | sequence and note numbers | `kofmi_voices.py` | works |
| Moves, chains, inputs, body flags | program and scripts | 16-byte attack records, script commands | `kofmi_moves.py`; hits through effects: `kofmi_effects.py` | works |
| What the victim plays per reaction | table `gPlayerDmgAnmArray` (595880): 5 animations per reaction number: standing, crouching, two fixed ones, in the air (P) | 16-bit numbers | `kofmi_table.py` | works |
| Throws | program | see `system_mechanics.md` | - | rules read; the victim's clips not matched |
| Sound | `se_p03te.pak` Japanese, `se_p03te_u.pak` English | 22,050 Hz | `kofmi_sound.py` | works (Japanese confirmed by the user by ear for Terry) |
| Program | `SLUS_209.23` | MIPS with names | `kofmi_code.py`, `kofmi_read.py` | works; the second one can fail on odd functions |

`kofmi_extract.py` runs everything. `kofmi_preview.py` draws pictures. `kofmi_rw.py` is the shared reader.

### Loose pieces
The game stores no motion for them. It calculates it every frame (P, from the program; addresses in brackets).
- A piece hangs on one body bone (Head or Spine1). Table per fighter, 5 numbers per piece: type, 1, body bone, number, address of the turn limits.
  Terry: `Defitm03te00tbl` (5a18c0), `Defitm03te01tbl` (5a2090). The bone numbers belong to the collision model (part 2 of the model pak).
- Type 3 to 14, hair: `PlayerItemTaskProcBoneFormMemory` (3c1f50). A spring back to the rest shape, no gravity.
- Type 15 to 28, jacket: `PlayerItemTaskProcBoneGravity` (3c16e0). Pulled down 1.63333 cm per frame, no spring.
- Type 1, cap: `PlayerItemTaskProcCap` (3ba400). Fixed on the head until a state bit makes it fall. Type 33, front hair: fixed, with a small random change of shape.
- Each frame, for each bone from the third of a strand on: new point = old point + speed; not below 1 cm over the floor; pushed out of the body shapes;
  the bone before it turns towards the point, inside the limits. Speed = distance moved, for hair minus (distance from rest) / (place in the strand from 0, + 8); then x 0.5.
- Turn limits: `DefTE1PLimAng` (5a0ce0), `DefTE2PLimAng` (5a0d20), `SkirtLimAng` (5a0c60). Body shapes (balls and capsules): `PlayerItemColTbl` (5a26c0).
- Terry's values: `characters/terry/pieces.json`. One value there is ours: `max_turn` 15. With the pure rule the ponytail snaps off the shoulder by 40 degrees in one frame of the idle, and hair turns over 100 degrees in fast moves.

### Attack record, 16 bytes
0 level, 1 hit height, 2 reaction, 4 unblockable, 5 damage, 6 chip, 7 push angle, 8 pushback in cm, 9 slow motion, 10 guard damage x10, 11 meter gain, 13 wall reaction allowed, 14 may KO. Others: ?

## Space and scale
- 1 unit = 1 cm. Y up, the model faces +Z. In the clips the fighter looks along +X and travel is on the bone `Root`.
- 3ds Max Biped skeleton, 31 bones in the `_full` models, 36 in the fight models (5 more in the chest). One finger bone per hand, no face bones.

## Frame data
Start is the first active frame. Damage is out of 200 health. Level `any` = blocked standing and crouching.

## Rules that differ from the engine
`system_mechanics.md`, section 8.
