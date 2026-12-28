# 2D-style moves in FightingEngine: fireballs, travelling spins, rising uppercuts

From the engine's manual (0.1.0, chapters 06-08, 11-13, 16) and its field list `combat-fields.json`. **Nothing here has run in the engine yet**: the tests are at the end.
FightMan ships no projectile and no motion input like 236; the manual's elbow examples show the projectile fields.

**Short answer**
| Move | Possible? | Missing |
|---|---|---|
| Fireball | yes, own projectile type | clash of two projectiles and reflecting have no field of their own |
| Travelling spin | yes: airborne state, several `[Hit N]` windows, speed from script | nothing |
| Rising uppercut | yes: `NotHitBy`, airborne state, launch reaction, long landing | nothing |

## Fireballs
In the move's `.festate`:
```ini
[Projectile 1]
frame = 13
bone = R_Hand
offset = 0.30, 0
speed = 0.07
radius = 0.16
frames = 70
count_group = ball

[ProjectileAttack]
level = mid
damage = 7
```
| Wanted | How |
|---|---|
| One on screen | entry condition `projectile.count.ball == 0` |
| Arc that falls | `rise` (up) and `gravity` (negative = down) |
| Several hits | `phase_sequence`, phase with `repeat.count` and `repeat.interval` |
| Stops at walls | lifetime `frames`, or `arena_exit_margin`; touching the floor removes it |
| Chip | `guard_damage` in the attack |
| Clash of two fireballs | **no field found.** Way round: give both a hit limit and accept that they pass each other, or test T2 |
| Moves that ignore fireballs | `NotHitBy`, `level = projectile` |
| Reflect or absorb | absorb: `NotHitBy`; reflect: not found. A copy fired back by `on_hurt` is an idea, not tried |

**In 3D:** a straight ball misses anyone who sidesteps, so it is weaker than in 2D. `homing.turn_deg` fixes that and quickly becomes too strong: keep 0, or at most 1 degree for a few frames.
Strong at full range because 3D fighters have no jump over it: limit the lifetime to about 4 m and keep recovery long.

## Travelling spins
A state with `stance = airborne`, forward speed from the clip or `VelSet`, and one `[Hit N]` per kick:
```ini
[Hit 1]
active = 11, 12
damage = 4

[Hit 2]
active = 19, 20
damage = 4
```
- Goes over lows because lows don't target airborne fighters (`targets`), and over fireballs with `NotHitBy` `level = projectile`.
- All hits must connect: small `hit_pushback`, and the reaction must last longer than the gap.
- **In 3D:** turn off tracking after the first hit (`turn.phases` with `until_active`), and check carry: a spin moves the opponent several metres.

## Rising uppercuts
In the State Script (`.fecs`):
```ini
[State rise_test, Safe]
type = NotHitBy
frame = 0
level = all
duration = 8
```
- Then airborne, hit reaction = launch, and a separate landing state of 15 frames or more without `ctrl`: that is the punishment.
- `reaction_routes` with `"posture":"air"` decide what a second hit in the air does.
- **In 3D:** it beats every wake-up attack. Short invincibility, no tracking and long landing keep it fair.

## What they need around them
| Need | How | Limit |
|---|---|---|
| 236 + P | `command = D, DF, F + P`, `time = 15`, `buffer.time = 3` | up to 64 frames in total |
| 623 + P | `command = F, D, DF + P` | order the route above 236, or 236 wins |
| Half circle, 360 | more steps; for 360 an input object whose `directions` allow neighbours | jump on "up": start 360 only from a state without jump |
| Charge | `/40B, F + P` | up to 256 frames |
| Super 236236 | same, `time = 30`, route **above** 236 | the broader route below it takes the input otherwise |
| Cancel | route in the normal's state with `landed` or blocked, `start`, `end`, `execute` | `hitstop` above 0 drops presses |
| Super freeze | `SuperPause`, `duration`, `pause_projectiles = true` | not tried |
| Jump-ins | jump states with own routes; `level = high` or mid against crouching guard | cross-ups: guard is decided by facing, test T5 |
| Hard and soft knockdown | the reaction's state and its `next` | - |

**Conflict to know:** in this project down and up also mean crouch, sidestep and jump. 236 begins with down, so the crouch start must have the special's routes too.

## Engine tests to run
Copy FightMan as `Test2D`, put the move on `elbow` or a new state, then start with `python 07_test/tools/simulate.py --player "<...>\Test2D\character.fedef" "..."`
(its buttons 1-4 are B7, B6, B5, B8: bind the command to `B7` for button 1).
| # | Files and input | Expected |
|---|---|---|
| T1 | the fireball above, command `D, DF, F + B7`; `"n:60 d:3 df:3 f+1:3 n:120"`, `--far 1.5` | state starts, opponent hit about 1.5 m / 0.07 = 21 frames after frame 14 |
| T2 | T1 on both sides, same input after `\|` | shows whether projectiles pass each other (expected: yes, both hit) |
| T3 | T1, opponent `u:3` (sidestep) when the ball leaves the hand | no hit |
| T4 | uppercut with `NotHitBy` 1-8; opponent's jab timed to frames 1-8, then 9-12 | no hit, then hit |
| T5 | jump attack landing behind the opponent, who holds back | tells which side has to block |
| T6 | 623 above 236, input `f d df f+1` | uppercut, not the fireball |
| T7 | T1 with `projectile.count.ball == 0`, input twice within 40 frames | one ball |
| T8 | T1 fired 1 m from a wall (`--stage cage`) | ball ends at the wall or its lifetime, no error |
