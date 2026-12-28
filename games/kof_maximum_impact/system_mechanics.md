# KOF: Maximum Impact: system mechanics

Every rule of the game itself. One fighter's own moves: `characters/<name>/`.

**Sources.** Unless a line says otherwise, a number was read from the game's program or a fighter's files (disc SLUS-20923), with the tools in `tools/`.
Names in `code font` are the functions or tables: `kofmi_read.py GAME.iso NAME` shows them. Marks: **[computed]** = worked out from those numbers,
**[?]** = not certain. Nothing was checked in the running game yet.
60 frames = 1 second. Distances in cm. Frames count from 1. "Free" = can act again.

## 1. Health, damage, stun
| Rule | Value |
|---|---|
| Health | 200 |
| Story mode only: factors by difficulty | damage 0.8 to 1.6, health 0.9 to 1.2 |
| Combo scaling | 100, 90, 80, 70, then 50%. The step moves on when a hit comes from another attack than the hit before (`player_get_dmg_revise`). In a move with several hits the first hit uses the present step, the others the next one |
| Rounding | the health left loses its fraction, so every hit is rounded **up** (`player_set_damage`). Checked with a guide's totals: Terry's 11 hits = 62, Maxima's 4 hits = 39 |
| Counter hit | damage x1.5, only while the victim is in a `counter` window of a move. Terry has them on specials and supers, not on normals |
| Chip damage | own value per move: normals 0, Terry's specials 2 to 4 per hit, Buster Wolf 6. Chip does not KO |
| Hit stop | 4 frames (`HITSTOP_COUNT`) |
| Slow motion after some hits | speed 25% rising to 100% over 16 frames |
| Juggle limit | none found. Scaling and reset (below) do that job |

**Stun after a hit on the ground: frame from which the victim is free**
| Strength | Standing | Crouching |
|---|---|---|
| Light | 14 | 16 |
| Medium | 16 | 18 |
| Heavy | 20 | 22 |
| Stagger | 26 to 27, walks back 73 to 119 | 37 |
| Trip / sweep | 44 / 58 (sweep: invincible 50 to 58) | same |
| Crumple | falls, then lies | same |

- Example: LP leaves the attacker about +3, d+LK about +1 **[computed]**.
- Hits from behind use their own list of reactions.
- Pushback is a value per attack (cm, at most 100). It starts fast and slows down over the stun: `1 - (1 - t)^5`. Only victims who stand, crouch or lie are pushed; sweeps and launches are not.
- **Flights** (`player_dmg_*_work`: gravity, forward, up, drag; height = up x t - 1.5 x gravity x t^2, cm and frames): normal launch 0.25/12/13, spinning 0.25/22/12, straight down 1.0/10/0, upward (Rising Tackle) 0.35/5/20, far (blow-back) 0.13/35/4, hit in the air 0.35/10 or 13/12.
- **Reaction 43 carries the victim** 5 cm up per frame with the attacker until the last hit (Rising Tackle HP).
- **Hit model:** 16 balls and tubes in part 2 of the costume's pak. Terry: hand 15.5 cm, forearm 12.4, foot 22.6, shin 17.4, thigh 18.6, head 20.
- The travel of a chained attack counts from the first attack of the chain (`kofmi_chain.py`).
- **Hit in the air by a light to heavy attack: reset.** The victim falls for 42 to 45 frames and is invincible from frame 11 or 17.
- **Hit in the air by a launching attack: can be juggled.** Those falls have no invincible frames.
- A lying fighter can be hit (29 frames of reaction).

## 2. Guard
| Rule | Value |
|---|---|
| Input | hold back; down-back crouches |
| When it starts | only while the opponent attacks within 300, or a projectile is within 300. Otherwise back walks backward |
| Levels | `any`: standing and crouching guard. `overhead`: standing only. `low`: crouching only. `unblockable` |
| Overheads | all jump attacks, and a few moves on the ground |
| Guard stun, standing | 8 light, 10 medium, 12 heavy, 16 other, then 7, 9, 11 or 15 frames to lower the guard |
| Guard stun, crouching | 10, 12, 14, 18 |
| Can lowering the guard be cancelled? | **[?]** |
| In the air | no guard found |
| Cross-up | the game looks at the posture, not at the side. **Whoever is guarding already keeps blocking an attack that passes over them** |

**Guard gauge:** 15 points. A blocked attack takes 1 (all of Terry's except Buster Wolf: 0). At 0 the guard breaks: 33 frames, thrown back 60. The gauge is full again after 300 frames.

**Guard cancels:** during guard stun only, 1 stock each.
| Input | Does |
|---|---|
| HP+HK | counterattack (animation 264), 5 damage, no meter gain. Every fighter has one, start-up 8 to 23. Terry: frame 20, invincible 1 to 41 |
| LP+LK with forward or back | roll |

## 3. Throws
| Rule | Value |
|---|---|
| Input | forward or back + HP (reach 80) or + HK (reach 70) |
| Damage | 20 (Terry) |
| Does not work on | opponents who guard, are in stun, in the air or lying |
| Protection | 5 frames after recovery or guard, 16 after certain moves |
| Break | **press the same button as the thrower.** Window for Terry's: 16 frames (HP throw), 10 frames (HK throw) |
| Command throws | checked at 140; some fighters' can be broken with other buttons, most have no break |

## 4. Meters
- Power: 3 stocks of 100. Attacker gets the value in the move table (Terry: 10 per hit, 0 for the counterattack). The victim gets half of the damage. A special gives 5 when used.
- The first hit of a round gives its side 1 stock.
- Super moves cost 1, 2 or 3 stocks. Terry: Power Geyser 1, Triple Geyser 2, Buster Wolf 3.
- Also paid with stocks: guard cancels.
- No other meter found (no health-based power-up).

## 5. Attacks: chains and cancels
- **Chains ("stylish moves"):** each normal lists its next attacks: button, time window, new animation. All of Terry's need contact (hit or block). His 41 steps: `moves/chains.csv`.
  The game's list also has conditions such as "opponent in the air"; Terry uses none.
- **Normals into specials and supers:** only in the windows of the column `cancel`, mostly "after contact". Basic LP, HP, LK, HK, d+LP, d+LK and d+HK have none: they only chain.
- **Command moves** (f+HP, df+LP and so on) can also be cancelled during their first frames, without contact.
- Free cancel of specials into supers: none in Terry's data.
- A special input has a priority number: 20 supers, 10 and 11 specials, 1 command moves.
- **Aim:** an attack turns to the opponent once, at its start. It does not follow after that.
- **Hit test:** 16 body parts. Each attack names its hitting parts. An invincible part, or a part that blocks by itself ("guard point"), is set per frame.

## 6. Movement
### On the ground
| Movement | Input | Frames | Travel | Invincible | Free from |
|---|---|---|---|---|---|
| Walk | forward / back | - | 5 / 4 per frame | - | always |
| Run | f f | - | 10 per frame | - | always |
| Backstep | b b | 33 | -190 | none | 27 |
| **Sidestep into the background** | LP+LK, or L | 30 | 107 sideways | **1 to 10**; arms and left leg also 12 to 24 | 26 |
| **Sidestep to the viewer** | down + LP+LK, or R | 30 | 96 sideways | **1 to 10** | 26 |
| Sidewalk | hold the sidestep | loop of 54 | 2.5 per frame, 10 degrees off the pure side direction | none | into normals or a jump at once |
| Forward roll | forward + LP+LK | 30 | +246 | 1 to 17 | 28 |
| Back roll | back + LP+LK | 35 | -238 | 1 to 19 | 33 |

- A sidestep can be cancelled into a special or super in its first 5 frames.
- **What beats a sidestep:** an attack that is still active after frame 10, and throws after the invincible frames **[computed]**. There is no "homing" flag.
- **Turning:** standing and crouching fighters turn to the opponent, at most 10 degrees per frame. More than 80 degrees: a turn of 25 frames. Nobody turns during an attack or in the air.
- Fighters stay within 1000 of each other. Bodies push each other on the ground. A jumper passes over a grounded fighter, so cross-ups exist.

### Jumps
Height at frame t: `up x t - 1.5 x 0.35 x t^2`. Distance = forward speed x frames; backward x0.75.
| Jump | Input | Speed forward / up | Height | Frames in the air | Distance |
|---|---|---|---|---|---|
| Hop | tap up (released within 4 frames) | 5 / 15 | 107 | 29 | 143 |
| Normal | hold up | 5.5 / 18 | 154 | 34 | 188 |
| Long hop | after d or a run, tap up | 9 / 15 | 107 | 29 | 257 |
| Super jump | after d or a run, hold up | 10 / 18 | 154 | 34 | 343 |

Height, frames and distance **[computed]**. The direction is fixed at take-off, along the line to the opponent. No steering, no guard and no turning in the air.

### Falling and getting up
| Action | Input | Frames | Travel |
|---|---|---|---|
| Quick recovery | LP+LK in the first 2 frames on the ground | 32 to 43 | forward 284 to 340, back 218 |
| Get up | wait or press up | 12 | 0 |
| Roll sideways | direction + button while lying | 38 to 40 | 118 to 146 |

No invincible frames are written in these animations. Whether the lying posture protects: **[?]**.

### Stage and walls
- Stages end in walls: a circle (radius 1195, one stage 595) or a rectangle (about 450 to 1025 from the middle). **No ring-out found.**
- Hit into a wall on the ground, within 0.2 s of the hit: **wall stagger**, 26 frames, free from 20, pushed 115 to 131 off the wall. At most 5 per combo.
- Hit into a wall in the air: **wall bounce**. At most about 6 wall reactions **[?]**.
- Only attacks with a flag in their record cause wall reactions.

### Rounds
- Health is full again each round; survival modes give some back by the time left (`LIFE_HEAL`).
- Rounds and time are options (`GameOptionDefault` = `0 3 1 1 0 1 0`). Byte 0 is the difficulty. Which byte is what else, and the length of a second on the clock: **[?]**.
- The taunt has its own button.

### Mission and practice mode
- 40 missions (`MissionSetWorkTbl`, 64 bytes each: fighters, time, one goal with a number, handicaps). The goals are counts, for example hits or guards (`MissionSetPlayingCheck`). **No mission stores a button sequence.**
- Practice mode has only a menu and settings (`PracticeGame...`, `pause_practice_menu`). No combo trials, tutorials or starter combos were found by name. The Xbox version was not checked.

## 7. Anti-airs, over all 20 fighters
All windows: `<fighter>_moves.csv` and `antiair.csv` from `kofmi_moves.py GAME.iso OUT all`.
| Kind | Data | Examples |
|---|---|---|
| Rising special | first hits on frame 3 to 8 (depends on the fighter), 14 to 20 damage, **whole body invincible from frame 1 to about the first active frame**, launches, 42 to 73 frames long | Terry's Rising Tackle, Ryo 1 to 6 or 8, Rock 1 to 14, Yuri 1 to 8, K' 1 to 9 |
| Only the upper body invincible | from the start to about the first active frame | Kyo, Mai, Leona, Lien |
| Guard point on hip, belly, chest | first 10 to 17 frames | Kyo, Ryo, Ralf, Duke, Seth |
| Normal: d+HP | hits on frame 4 to 12 (Duke 19), 13 to 20 damage, usually no protection. The jumper is reset, no combo | nearly everyone |

- The jumper has no guard, so a hit that reaches always counts.
- **No rule for cross-ups:** the rising move aims once at its start and goes up almost straight. The jumper wins if they are behind by then.
- The price is the recovery: a missed rising special leaves the fighter open for 40 frames and more.

## 8. How to build each in FightingEngine
Judged from the project's documents. **Nothing of this game was run in the engine yet.**
| Mechanic | Way | State |
|---|---|---|
| Health, damage, chip, stun, pushback | table values, like the other fighters | known to work |
| Back to guard, light and heavy stun, levels | FightMan's guard; `any` level = blocked both ways | known; `any` = the special-low twin built for Paul (`special_lows()` in `tekken_defence.py`) |
| Guard only while the opponent attacks | walk back unless the opponent attacks near | not tried |
| Guard already held stays valid on a cross-up | unknown | not tried |
| Guard gauge and break | counter variable, guard break reaction | parts work for Alice; the gauge not tried |
| Guard cancels | exits from guard stun that need meter | not tried |
| Throws with same-button break | sheet setting `throw_break` | works for Alice |
| Three stocks | one meter of 300 | not tried; Alice's gauge shows that meters work |
| Chains after contact only | string rows (`after`, `cancel`) with a contact condition | strings work; the condition needs a test |
| Special and super cancels | window plus contact condition | not tried |
| Sidestep, sidewalk, rolls | own clips; `NotHitBy` for the invincible frames | not tried with this game's numbers |
| Invincible body parts, guard points | `NotHitBy` works by level, not by part; body regions | not tried; whole body first |
| Hop, jump, super jump | four jump states with own speeds, chosen by how long up is held | same work as Skullomania's jumps |
| Air reset or juggle | two air reactions, one with `NotHitBy` | not tried |
| Quick recovery, side rolls on the ground | FightMan's get-up options | known |
| Wall stagger and bounce | wall routes | works for Paul, with other values |
| Counter hit only in windows | condition on the victim's state and frame | not tried |
| Slow motion after a hit | not searched | open |

## 9. Order of work and open points
Order: guard and stun, movement, jumps, chains, cancels, power stocks, guard cancels, guard gauge, wall.
Moves that hit through an effect: their damage is in the fighter's attack table, in rows that no animation uses (Terry's: `characters/terry/edit_list.md`, item 9).

Open: the options for time and rounds; juggle limit; everything marked [?].
