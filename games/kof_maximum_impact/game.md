# KOF: Maximum Impact: sources, formats and tools

Terry is being ported (`characters/terry/`). Rules of the game: `system_mechanics.md`. **To extract a fighter: `EXTRACT.md`.**
Marks: **P** proven from the bytes, **L** likely, **?** unknown.

## The game
- PlayStation 2, USA, SLUS-20923, 60 fps (P). RenderWare 3 (P). 3D, one against one. 20 fighters.
- Buttons: LP, HP, LK, HK, and a taunt. L and R sidestep.
- The program keeps the names of its functions and tables (P). Nothing met so far is encrypted.

## Where the data is
| What | File | Format | Tool (`tools/`) | State |
|---|---|---|---|---|
| Disc | the ISO | ISO 9660, `.AFS` and `.pak` archives | `kofmi_disc.py`, `kofmi_pack.py` | works |
| Model, skeleton, weights | fighter's model pak | RenderWare DFF, plain geometry (not the PS2-only form) | `kofmi_model.py` | works |
| Textures | same pak | TXD, 8-bit with palette, swizzled | `kofmi_model.py` | works |
| Animations | fighter's animation pak | RenderWare ANM, 36-byte keys, uncompressed | `kofmi_clips.py` | works |
| Travel | command `move` in the move scripts | cm per frame | `kofmi_clips.py` puts it on the bone Root | works; the feet stand still on the ground |
| Hand and face shapes | `te_rh01`, `te_lh01`, `te_face01` | shape morphs | - | found, not extracted |
| Cap, hair, jacket hem of the fight models | `ITM.AFS` | separate moving pieces | - | not extracted; the `_full` model has them fixed on |
| Moves, chains, inputs, body flags | program and scripts | 16-byte attack records, script commands | `kofmi_moves.py` | works; hits through effects are missing |
| Throws | program | see `system_mechanics.md` | - | rules read; the victim's clips not matched |
| Sound | `se_p03te_u.pak` | 22,050 Hz | `kofmi_sound.py` | works, English (`_u`) and Japanese (`se_p03te.pak`, confirmed by the user by ear for Terry) |
| Program | `SLUS_209.23` | MIPS with names | `kofmi_code.py`, `kofmi_read.py` | works; the second one can fail on odd functions |

`kofmi_extract.py` runs everything. `kofmi_preview.py` draws pictures. `kofmi_rw.py` is the shared reader.

### Attack record, 16 bytes
0 level, 1 hit height, 2 reaction, 4 unblockable, 5 damage, 6 chip, 7 push angle, 8 pushback in cm, 9 slow motion, 10 guard damage x10, 11 meter gain, 13 wall reaction allowed, 14 may KO. Others: ?

## Space and scale
- 1 unit = 1 cm. Y up, the model faces +Z. In the clips the fighter looks along +X and travel is on the bone `Root`.
- 3ds Max Biped skeleton, 31 bones in the `_full` models, 36 in the fight models (5 more in the chest). One finger bone per hand, no face bones.

## Frame data
Start is the first active frame. Damage is out of 200 health. Level `any` = blocked standing and crouching.

## Rules that differ from the engine
`system_mechanics.md`, section 8.
