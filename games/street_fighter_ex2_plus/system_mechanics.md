# Street Fighter EX2 Plus: the game's rules, and how to build them

**[data]** read in the program · **[source]** Angelgrimm's move list (GameFAQs, 2000) · **[guess]**. Not yet watched in the running game.

## 1. Health, damage, stun
- Health 200 [data]. Damage = row of the attack x strength level (32 columns), then x 23-44/32 by difficulty [data].
- **Combo scaling** by hit count: minus 0, 2, 4, 6, 8, 8, 10, 10, 12, 12, 14 of 32 parts; victims in the air lose more; the same move again does 1/2, then 1/8; low health reduces it further.
  Moves with flag 0x100 skip the scaling [data]. Smallest hit: 2.
- **Dizzy:** not found.

## 2. Guard
- Hold back. Low attacks fail against standing, jumping attacks against crouching guard [data].
- **Chip** 1/8 of the damage, 3/16 for supers, 1 to 12 points [data]. Normals probably do none [guess].
- **Guard Break:** same-strength P+K, 1 bar. Cannot be blocked, active 27-44 of 71 frames [data].

## 3. Throws
Close, with a direction; also in the air [data: move numbers]. Range and escape: open.

## 4. Super gauge
- 150 points = 3 bars. Hits give the attacker the move's value and the victim half; a blocked hit gives half and one eighth. Nothing is gained during Excel [data].
- Super 1 bar, Meteor Combo 3 bars, Guard Break 1, Excel 1 [data for the command checks; the deduction itself was only partly read].
- **Cancels** [data]: normal → special → super → Meteor, only after the hit or block. A super cancels into another super (Super Cancel), never into itself.
- **Excel** (MP+MK [source]): 150 frames in which different normals and specials chain [data].

## 5. Movement, falling, stage
Jumps, dashes forward and back. Recovery in the air, rolls when getting up, wall behaviour: not read.

## 6. How to build each in FightingEngine
| Rule | Way | State |
|---|---|---|
| Gauge, costs | `gauges`, `PowerAdd`, `trigger1 = gauge.x >= 50` | standard, used by Paul |
| Cancel ladder | routes from state to state, only `landed` or blocked | standard |
| Chip | `combat_rules.guard_damage` | in the manual's field list; used by Paul's rules |
| Combo scaling | `damage_dealt` rows by `combo.hits` | used by Paul |
| Excel | a timer variable that opens extra routes | not tried |
| Super freeze | `SuperPause` | not tried |
| Projectile, invincibility | [_shared/2d_style_moves.md](../../_shared/2d_style_moves.md) | not tried |

## 7. Open
Frame advantage (block strength table found, not turned into frames), dizzy, air recovery, throw range, dash distances.
