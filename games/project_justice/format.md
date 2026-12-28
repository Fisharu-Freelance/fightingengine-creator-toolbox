# Project Justice (Rival Schools 2, Dreamcast, Europe): the disc

State: 28 December 2026. Worked out from the user's disc; helped by the [notes on the first game](https://github.com/openkumite/ok_rival_schools_converter/blob/HEAD/docs/FORMATS.md), whose structures it shares.
Tool: `tools/pj_read.py` (`list`, `moves`, `hits`, `preview`). It reads the disc image directly, nothing needs unpacking. No encryption met in the files used.

| File | Content | State |
|---|---|---|
| `UPLMDL.AFS` | 42 fighter models, packed | **read:** shapes and skeleton, 25 fighters looked at |
| `XPLTEX.AFS` | 336 texture files (more than one costume each), packed | unpacking tried on 5; pictures not decoded |
| `WPLMOT.AFS` | 92 motion files, not packed | table and clip structure as in the first game; not yet put on a skeleton |
| `1ST_READ.BIN` | program with commands, states, hits and move names; loaded at `0x0C010000` | records found, hits readable, most fields not named yet |
| `YPLPACK.AFS` | a fighter's sounds, model and motions together | recognised |
| `ZADX0-2.AFS` | music and voices in ADX, a well-known format | recognised |
| `3SYS.BIN`, `UDCSDM.AFS` | unknown; the second doesn't begin like an archive | not needed so far |

**Packing:** a u16 of flags, then one u16 per flag from the top bit: 0 = as it is, 1 = copy (top 5 bits length, low 11 how far back, in u16). Length 0: the next u16 says. Copy of 0 from 0 = end.
**Model:** a table of addresses; the first is a list of textures, the others are nodes: flags, shape, place (3 floats), turn (3 whole numbers), scale (3 floats), child, sibling. Shapes are Sega's NAOMI format. 1 unit = 1 cm.
Hands, faces and weapons appear several times in one place: the game shows one of them.
**Fighter record:** begins `0x00040004`; +12 commands, +16 and +20 sizes, +24 hits. 30 found for 43 names in the program, so which record belongs to whom is **not settled after the first ones**. 14 records share one hit table.
**Hit, 24 bytes:** first frame, frames, damage, then as in the first game (reaction, guard, stun, push ...), not checked field by field. Example, record 0: frame 5, 2 frames, 3 damage.

**Next:** motions on the skeleton, textures, which record is whose, commands. Then compare a few moves with the running game.
