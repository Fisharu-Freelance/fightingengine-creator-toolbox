# Street Fighter EX2 Plus: sources, formats and tools

**[data]** read in the game's files or program · **[source]** from a guide · **[guess]** fits, not proven. Nothing here was compared with the running game.

## The game
- PlayStation, USA, SLUS-01105. 60 frames a second, 200 health [data], six attack buttons, 2D rules with 3D bodies, one against one.
- Notation: 236 = down, down-forward, forward (facing right); L M H = light, medium, heavy; P K.

## Where the data is
| What | File | Format | Tool | State |
|---|---|---|---|---|
| Program and shared tables | `SLUS_011.05` | loads at 0x80130000 | - | parts read |
| Fighter: hurt and hit spheres, attacks, motions, model | `PL/PxxX.PAC` | 5 sections, see [knowledge.md](knowledge.md) | `ex2_motion`, `ex2_moves` | motions and attacks work; model not converted |
| Fighter's own program | `OVL/PLxx_1.OVL` | loads at 0x8002c000 | - | commands and specials read for 06 |
| Shared motions | `PL2/BAS.PAC` | as section 3 of PxxX | `ex2_motion` | works |
| Voice, win voice, shared sounds | `PLSND`, `PLWSND`, `SND3/PLAY.PAC` | Sony VAB | `ex2_sound` | works, nobody has listened yet |
| Faces, effects | `PLTEX`, `PLNMD`, `MOG16` | unknown | - | not read |

No encryption was met.

## Space and scale
- Y points down. Angles: 4096 = one turn, matrix = Z x Y x X [data: with this order the feet stay level to 0.5 units in the stance; five other orders fail].
- 19 bones: Hip, Spine, Chest, Head, collar/upper arm/forearm/hand, Pelvis, thigh/shin/foot. Which side is "L" is a guess.
- The game states no body height. Skullomania's bones are exactly as long as Ryu's, Ken's, Guile's and Dhalsim's [data]: average height within this game.

## Frame data
`moves.csv` counts from 1 and `from` is the first active frame. `length` is the length of the motion; specials that move by program last until they land.
Damage is the middle column of the game's strength table, out of 200, before combo scaling.
