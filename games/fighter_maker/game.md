# Fighter Maker (PlayStation): sources, formats and tools

How sure each fact is: **[code]** read in the game's own program, **[tested]** compared by a test, **[seen]** checked in pictures,
**[guess]** fits the data, not proven. Nothing here was compared with the running game yet.

To get a fighter out: [EXTRACT.md](EXTRACT.md). The rules of the game: [system_mechanics.md](system_mechanics.md).
Its stock attacks as a kit for original characters: [prototyping.md](prototyping.md).

## The game
- Fighter Maker, PlayStation, USA, SLUS-00641. A 3D one-against-one fighter with a move editor.
- Frame rate: one game step for each picture, 60 a second [code; not measured in the running game]. Health 200 [code].
- Attack buttons: high, mid, low = triangle, square, cross. The move record stores pad bits: 0x10, 0x80, 0x40; bit 0x08 (R1) is an
  extra button held with them [bits: tested on all fighters; which name the game gives R1: unknown]. Here: `H`, `M`, `L`, `+R1`.
- Directions as on a number pad (2 down, 4 back, 6 forward, 8 up) [seen, fits all 761 strikes].

## Where the data is
Track 1 of the disc image (2352-byte sectors, ISO 9660, 259 entries). Track 2 is music as CD audio; the 30 .DA entries point to it.

| What | File | Format | Tool | State |
|---|---|---|---|---|
| Model, bones, textures | `FIGURE0/<CODE>.AOZ` (costume 1), `FIGURE1/<CODE>2.AOZ` (costume 2) | packed: .tmd .tim .lab .kob | `fm_aoz.py`, `fm_model.py` | works |
| Stance, steps, guard, run | `KIHON/K_<CODE>.MEM` | below | `fm_motion.py` | works |
| Strikes with frames and damage | `DAGEKI/D_<CODE>.MEM` | below | `fm_motion.py`, `fm_moves.py` | works; a few bytes unknown |
| Throws, both fighters | `NAGE/N_<CODE>.MEM` | below | same | motions work; range, escape, back throws unknown |
| Win, lose | `KATIMAKE/M_<CODE>.MEM` | below | `fm_motion.py` | works |
| Hit reactions (all fighters) | `OTHER/YARARE.MEM` | below | `fm_motion.py` | works |
| Getting up (all fighters) | `OTHER/TOKUSHU.MEM` | below | `fm_motion.py` | works; names are ours |
| Computer opponent | `LOGIC/L_<CODE>.MEM` | 16-byte rows | - | not read |
| Name, origin, style | `PROFILE/P_<CODE>.MEM` | text from 0x300 | - | readable in any hex viewer |
| Fight sounds (all fighters) | `MISC2/FIGHT.VH` + `.VB` | Sony VAB | `fm_sound.py` | works; no voices by fighter found |
| Portraits | `MISC2/ZENSIN.ARC` + `.IDX` (`skullo.cmp` at 0x72b0, 0x20e1 bytes) | .cmp | - | not read |
| Music | track 2 | CD audio | - | any CD audio program |
| Stages | `STAGE/` | - | - | not looked at |

Nothing is encrypted. There is no motion library shared between the fighters: each has its own files. All fighters have the same
15 bones and the same file layout, so any motion can be played on any fighter; the game does this in its editor and corrects the hip
height (80051ee4, 800520f4) [code].

## Space and scale
- Game axes: X = the fighter's left, **Y down**, toes to -Z. Our files: Y up, facing +Z. Angles: 4096 = a full turn, order Y, X, Z
  (matrix Ry * Rx * Rz) [tested].
- Size: **1.80 m is our choice**, the game gives no height. Skullomania is 678 units tall, so 1 unit = 2.655 mm; other fighters
  649 to 798 units. Hit offsets and radii in the move records are in quarter units [code].
- `Root` is a bone we add on the floor; it carries the travel. `Pelvis` carries the height and the turn.

## Formats
**.AOZ** [tested: same bytes as the game's own unpacker]: see the top of `fm_aoz.py`.

**Model:** Sony TMD with 23 objects: 13 body parts and 5 shapes for each hand. Only textured triangles (0x24) and quads (0x2c) with one
normal a face on Skullomania; other bodies also use types 0x20, 0x34, 0x3c, which the tool does not read yet. **Stiff parts, no weights**: every corner follows one bone and neighbours overlap at the joints. In our GLB every corner
has weight 1.0 on its bone. In the engine that gives the original look; soft joints would have to be added by hand.
`.lab`: 23 times s16 parent, x, y, z. `.kob`: 23 times u16, bone number -> object. Bones 0-14: pelvis, chest, head, left upper arm,
forearm, hand, right the same, left thigh, shin, foot, right the same; 15-22: other hand shapes, left and right in turn.

**Texture:** one 4-bit TIM, 256 x 252, 16 palettes. The tool puts all 16 colorings next to each other in one 1024 x 1024 picture.

**.MEM:** blocks of 8 KB. 0x000 memory card header, 0x300 the data ("payload", 0x1d00 bytes). In block 0:

| File | Records first | Motions | Motion table | Poses in block 0 |
|---|---|---|---|---|
| K | - | 21 | payload 0 | 79 |
| D | 40 strikes of 100 bytes | 40 | 0x1000 | 22 |
| N | 6 throws of 64 bytes | 12 (thrower, victim, ...) | 0x1000 | 34 |
| M | - | 2 | 0 | 87 |
| TOKUSHU | - | 22 | 0 | 78 |
| YARARE | - | 29 | 0 | 72 |

Every later block holds 87 poses. [code: table at 800e53a0]
- Motion table: u16 first pose, u16 last pose (low 10 bits); the high 6 bits of the first are the number of the step pair, 63 = none.
- Then step pairs, 2 x 16 bytes a motion (entry, exit): s16 forward (z), s16 side (x), s16 turn; byte 8 frames; bits 21-23 of the word at 8:
  body pose at that end (0 standing, 1 crouching, 2 on the back, 3 on the belly, 4 any pose = follow-up only); at 12 eight easing numbers of 4 bits.
- Then the poses, 84 bytes each; see class `Pose` in `fm_motion.py`.

**Playing a motion** [tested: 908 frames against the game's routine 800381e0, largest difference 2 of 4096 in an angle, 1 unit in hip
height; the travel along the floor was read in the code, not compared]: keys = entry, poses, exit. Each key lasts its frames and moves toward the next one. Easing: 0 even, 1 soft start (t*t), 2 soft end, 3 even.
Length = entry frames + frames of all poses.

## The strike record (100 bytes)
| Byte | Meaning | Sure? |
|---|---|---|
| 0-23 | name | [code] |
| 0x18, 0x19 | directions before the button | [seen] |
| 0x18 or 0x19 = 0x18 | while running | [guess]: Skullo Tackle, Battering Ram, Spear Punch, Palm Upper |
| 0x1a | button bits; at the same time the height (0x10 high, 0x80 mid, 0x40 low) | [code] |
| 0x1b | always 0x80 | unknown |
| 0x1c | inputs in the command: 1 button, 2 one direction, 3 two directions | [seen] |
| 0x1d | follow-up: how many frames after the link the input still counts | [code] |
| 0x1e | mostly 0x30 | unknown |
| 0x1f | damage | [code] |
| 0x20 | recovery: free to act at first active + active frames + this - 1 | [code: 80058058] |
| 0x24 (s16) | first active frame | [code] and [seen] |
| 0x26 | radius of the hit sphere, quarter units | [code] |
| 0x27 | bone that hits (numbers 0-14 above) | [code] and [tested], see below |
| 0x28 | active frames | [code] |
| 0x2a, 2c, 2e (s16) | centre of the sphere from that bone, quarter units, game axes | [code] |
| 0x30, 32, 34, 36 (s16) | reaction: front, back + counter, back, front + counter; numbers of YARARE | [code]; which side is "back" [guess] |
| 0x38-0x3a, 0x40-0x42 (s8) | throw of an airborne victim: side, up, away; second set on counter | [code]; units not worked out |
| 0x3c-0x3e, 0x50-0x52 (s8) | the same from behind | [code] |
| 0x44, 48, 4c | up to 3 moves this one follows (-1 = none); next byte: number of poses of it that are played first | [code] |
| 0x46, 4a, 4e (u16) | 511 = none, otherwise unknown | unknown |
| 0x53 | 0 normal, 1 cannot be guarded, 2 breaks standing guard, 3 breaks crouching guard | 1 [code], 2 and 3 [code, effect not seen] |
| 0x54, 56 (s16); 0x58, 59 (s8) | frame and number of two sounds | [code] |
| 0x5a, 5b | hit sound, counter hit sound | [code] |

**Test of the record:** in 29 of the 32 hitting moves the bone in the record is the hand, foot or head that reaches furthest forward during
the active frames. The other three are a knee, a shoulder and a head butt, as their names say. All sound numbers used exist in the bank.

**Throw record (64 bytes):** name, command as above, 0x1d damage [guess], three s16 at 0x20 near the length of the throw [unknown].

## Rules that differ from the engine
See [system_mechanics.md](system_mechanics.md): guard by height with three attack buttons, damage falls during a juggle, stun from damage.
