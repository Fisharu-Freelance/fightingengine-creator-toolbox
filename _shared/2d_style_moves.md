# 2D-style moves in FightingEngine: fireballs, travelling spins, rising uppercuts

From the engine's manual (0.1.0, chapters 06-08, 11-13, 16) and its field list `combat-fields.json`. **Played in the simulator on 28 December 2026 with Terry**, who has all of these moves: results at the end. Working example to copy from: `games/kof_maximum_impact/tools/kofmi_system.py`, `kofmi_effects.py`.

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
| Arc that falls | `rise` (up) and `gravity` (negative = down); played with Donald's hamburger |
| From the move table | column `shot` in `moves.csv`: `forward up gravity life`, e.g. `0.093 0.05 -0.0057 70` (metres per frame; `05_generate/tools/shots.py`). Leaves `bone` on frame `start` |
| Several hits | `phase_sequence`, phase with `repeat.count` and `repeat.interval` |
| Stops at walls | lifetime `frames`, or `arena_exit_margin`; touching the floor removes it |
| Chip | `guard_damage` in the attack |
| Clash of two fireballs | **no field found.** They pass each other and both hit (played) |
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
| Second jump in the air | `"air_jump": true` in the recipe's sheet: copy of the air states with a route from the first ones, so once per jump | adds the full jump height again: 3.4 m hip height at the top |
| Chains and cancels on contact | `chains` in the recipe: `{"from": ["1","2","3","4"], "up": true}` = each into every later one; `"to"` = into these; `"jump": true` = up jumps out | works on hit and on guard, a miss gives nothing. By hand: a command with the condition `contact.landed \|\| contact.blocked` |
| Air attacks from the table | `rules` = `air`: own state `m_air_...`, called from the jump, falls on after its last frame and lands | the same button may stand in the table twice, once for the ground and once for the air |
| Strings longer than two | column `after` = everything before it: `d,db,b+1 > 1 > 2` | each step is its own row |
| Goes on by itself | input `auto` with `after` and `cancel` | the move before is cut there |
| A move that does not hit | `level` = `none` | the start of a rush, a stance |
| Air special with its own flight | column `leap`: `up forward gravity`, m/s | empty = the jump goes on |
| Frames in which nothing hits him | column `safe`: `1-4` | also stops throws |
| Hit boxes of the original | column `boxes`: `frames:damage:forward up forward up`, metres; more hits with `\|` | for poses whose hand or foot is not where the 2D game hits. By hand: a hit part on `Root` with offsets |
| A thing in the hand during one move | `held` in the recipe (`05_generate/tools/held.py`) | becomes part of the model on its own bone, shrunk to 0.001 in all other frames |
| Several shots from one move | column `shot`: parts with `\|`, each `forward up gravity life @ frame ahead up` (metres from the ground under the thrower) | speed 0 is not allowed; a standing thing gets 0.0014 |
| A thing that lies there and explodes | `bombs` in the recipe: `{"d,db,b+2": {"rest": 6, "wait": 295, "radius": 0.9, "damage": 120, "touch": 10}}` | must come to rest above the floor (20 cm or more): the floor removes it. One at a time |
| Model of a thrown thing | `looks` in the recipe: `{"burger": {"glb": ..., "spin": 8, "moves": [...]}}` | one material per model |
| Throwing the opponent as far as the original | column `flight`: `up away \| up away` in m/s, standing \| in the air. MUGEN: pixels a tick x size of a pixel x 60 | one pair per move, not per hit |
| Only so many times per combo | `limits` in the recipe: `{"d,df,f+1": 2}` (`05_generate/tools/combo_limit.py`) | the next one knocks down with the body unhittable until the opponent is up |
| Sprites as poses | mark head, hands, feet and hips on the sprite, bend a similar 3D pose until they fit (least squares over the joints, small bends preferred) | needs the forward axis of the motion data checked first: a wrong axis still fits, seen from the side it looks turned |
| Attacks that snap from pose to pose | hold each pose in the clip, and `"blend_frames": 0` in the recipe's sheet (default 4) | idle and walk stay soft |
| 236 + P | `command = D, DF, F + P`, `time = 15`, `buffer.time = 3` | up to 64 frames in total |
| 623 + P | `command = F, D, DF + P` | order the route above 236, or 236 wins |
| Half circle, 360 | more steps; for 360 an input object whose `directions` allow neighbours | jump on "up": start 360 only from a state without jump |
| Charge | `/40B, F + P` | up to 256 frames |
| Super 236236 | same, `time = 30`, route **above** 236 | the broader route below it takes the input otherwise |
| Cancel | route in the normal's state with `landed` or blocked, `start`, `end`, `execute` | `hitstop` above 0 drops presses |
| Super freeze | event with `freeze`, `persistent_opponent_pause`, `pause_projectiles`; column `freeze` (below) | an input tapped during the freeze is lost |
| Jump-ins | jump states with own routes; `level = high` or mid against crouching guard | cross-ups: guard is decided by facing, test T5 |
| Hard and soft knockdown | the reaction's state and its `next` | - |

**Conflict to know:** in this project down and up also mean crouch, sidestep and jump. 236 begins with down, so the crouch start must have the special's routes too.

## Results (simulator, Terry against Paul and Terry)
H = number in Skullomania's `hybrid_plan.md`, T = the older list. Not seen by a person yet.
| # | Question | Result |
|---|---|---|
| H1 | Does a sidestep beat a rush? | **Yes, in time.** Step pressed 9 frames before the rush begins: missed on both sides. 3 frames before: one side missed, the other was hit. 3 frames or more after: hit, or guarded |
| H2 | Special blocked standing **and** crouching | **Works:** `both_heights()` in `tekken_defence.py` for hits, two shots with split postures for fireballs. Low beats standing guard, overhead beats crouching guard |
| H3, T5 | Jump-over: which way to block | **Away from where the attacker is now**, as in 2D games: after he has crossed, the direction switches. Holding the old one, or nothing: hit |
| H4, T6 | 236, 623, both sides of the screen, next to tap = sidestep | **Works** from standing, while walking and as player 2. A down of 3 frames starts a crouch first, no sidestep. 623 with a wrong diagonal gives a normal. 236236 not in this round |
| H5 | Normal into special | **Works** on hit and on guard. On a miss the special waits until the normal is over. If a chain and a special share the button, the order of the routes decides |
| H6, T4 | Rising move, safe in frames 1-4 | **Works exactly:** jabs that arrive in frames 1-4 miss, from frame 5 they hit |
| H7, T1-T3, T7 | Fireball | **Works.** Flies along the thrower's own direction. From 3 m a sidestep started as he begins beat it in 7 of 8 tries; at 2 m a ball of 30 cm radius always hit. Early steps lose: he aims when the move starts. Two at once: refused by the entry condition |

**For `line` moves:** `turn.entry = face` and **no** `turn.phases` is the whole recipe: he aims at the first frame and never turns again (measured: `yaw` stays the same through the move).
**For Skullomania's Ball:** a radius of 20 cm or less, or a late launch, if a sidestep should also beat it at 2 m.

| - | Super freeze | **Works** with all three fields: both fighters and a flying fireball stop for exactly 30 frames, then everything goes on as without it. Without `persistent_opponent_pause` the fireball flies on. `opponent_freeze` alone is unfair: the attacker goes on while the other cannot react |

## Set the rules in the move table
`05_generate/tools/rules_2d.py`, used by `build_character.py`. Three optional columns in `moves.csv`; fighters without them don't change.
| Column | Values |
|---|---|
| `rules` | `ground` = 3D move: sidestep beats it, at most 3 active frames. `line` = 2D special: aims on the first frame, then straight, keeps its active time. `air` = jump attack, no turning |
| `level` | also `any` (blocked standing and crouching) and `overhead` (beats crouching guard) |
| `freeze` | for supers: `30`, or `30@5` = 30 frames beginning on frame 5. It must begin before the hit |

More columns: `flight` per hit (`5 1 @ 4-6 ; 9 0 @ 20-24`), `boxes` for several hits in one move. A follow-up that nobody presses: input `auto` (always) or `auto hit` (only if the move before it hit), with `after` and `cancel`.
A super of several clips: one long clip with `boxes`, or a chain of `auto hit` rows (Powered Akira's Aerial Barrage).

Fighters with their own system file: `"rules_2d": {"<state>": {"rules": "line", "level": "any", "freeze": "30"}}` under `sheet` in the recipe.
By hand: the same fields in `attacks/<state>.festate`; the freeze is
```
[Event 1]
frame = 2
freeze = 30
persistent_opponent_pause = 30
pause_projectiles = true
```
Checked on a throwaway fighter: guards, freeze, faulty entries. `line` writes the same settings as Terry's 59 tested moves. A move whose arm sweeps sideways can still touch someone who sidesteps next to it.

Open: fireball at a wall (T8), rush and fireball against sidesteps of other fighters than Paul.

**Reading a trace:** `yaw` is the body's direction. `facing_offset_degrees` is only the angle left to the opponent, so the sum of both always points at him: that is not tracking. And no damage may be a guard: read the state.
