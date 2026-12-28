# System mechanics review and plan

Written 2026-12-26. Covers list items L1, L2 and L3 in `characters/paul/edit_list.md`. A review and plan; section 1 says what has been built since.

**Scope.** This is about rules, numbers and engine fields, described in our own words. The shared template (section 6) uses neutral
names and holds no game assets, so it can carry original characters with their own names, looks, moves, sound and stages.

**Evidence tags**
- **[sim]** played in the headless simulator today against TekkenDummy
- **[code]** read in our tools or the generated project
- **[field]** the name is in `combat-fields.json`; its behaviour is not tested by us
- **[manual]** described in the engine manual
- **[binary]** the name only appears in the engine's own error messages; undocumented, so treat it as a lead
- **[wiki]** from wavu.wiki, page named; read through an automated summary, so check a number on the page before relying on it
- **Unconfirmed** no good source, or not tested

**Since then:** grounded hits (1a), Paul's movement clips, jump attacks and perfect inputs are built; see `characters/paul/edit_list.md`. The rest stands.
The bound limit (1b) is built too, with the recommended answers to decisions 2 and 3; the two faults in section 3 are fixed.

The project was being edited during this review. Snapshot: `gen_fe.py` 19:52, `tekken_floor.py` 19:59, `Projects\Paul` 19:59.

---

## 1. Where it stands (2026-12-27)

**Built since the review:** grounded hits, bound once per combo, wall splats, tracking and homing, neutral guard, damage scaling, counter-hit damage, tailspin, power crush, low parry, throw breaks,
Rage damage. All work in the simulator; none is confirmed by hand yet. Per item: section 2 and `characters/paul/edit_list.md`.

**Strong Aerial Tailspin** is a second mid-air extender next to Tornado (which is our bound), with its own count: a hit spins the opponent up for a follow-up, two per combo, a third
pushes far away [wiki Attack]. In the game's data it is hit condition 723 (airborne) with value 20 and reaction `aDw_drill_L`; Paul has it only on DPD.1. **Built** in `tekken_tailspin.py`, with the
spin held longer (hittable 72 frames instead of 48) so running 2 connects. Longest carry measured with it: 4.8 m; 6.1 m with three in a row, whose last one is the push. The ring edge is 8.3 m from the start.

**Missing:** floor breaks; frame advantage and combo scaling after a wall break.

The engine has more than the manual says: combo limits, health pools, reversals, clash, wall durability. [field, binary]

---

## 2. Status of every mechanic

Status: **Done**, **Partial**, **Missing**, **No setting found** (the engine may not support it).

### 2.1 Movement

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Walk | Forward, back | Partial | FightMan's clips (edit item 4). `REBIND` in `assemble_project.py` |
| Dash, run | f,f; hold for a run; running moves need about 32 frames [wiki Run] | Partial | Dash clips bound, routes built. The 32-frame rule was not found in our code |
| Backdash | b,b; stays in standing guard; cannot repeat into itself [wiki Backdash] | Partial | Built. Guard during it is **unconfirmed** here |
| Backdash cancel (KBD) | Cancel through d/b | Done | `movement_extra()`; checked earlier in the simulator |
| Sidestep, sidewalk | Tap or tap then hold; side moves start about frame 10 [wiki Sidestep] | Partial | Works, wrong pose (edit item 5). FightMan's step also has `evasion.frames = 9` |
| Crouch levels | Half crouch at 6 frames, full at 11 [wiki Crouch] | Missing | One crouch level. Could use `stance_name` + `when.frame` |
| While rising | 6 frames from full crouch [wiki Crouch] | Done | First 5 rising frames, `movement_routes()` |
| Instant while rising | Same, as fast as possible | Unconfirmed | Not in the baseline as its own test |
| Crouch dash | Character specific | Done | `extra_commands` (qcf), `add_motion_attacks()` |
| Jumps | Airborne from frame 9 [wiki Jump] | Partial | FightMan's jump; directional jump moves fail (edit item 4) |
| Back-turned | No guard until turned, about 6-7 frames [wiki Back turned] | Partial | Turn states exist, but our routes require `back_turned: false`, so no back-turned moves |
| Tracking | Each move follows a step to one side, or not | Built, not per side | `turn.phases` (rate, cone, budget, `lose_evading`). A step was hit by f+3 and by f+2 [sim] |
| Homing | Catches both sides | Built | Trail only, `homing_effects()`. FightMan's `high_kick` shows a full setting: cone 360, `lose_evading` false |

### 2.2 Guard and hit levels

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Stand and crouch guard | Back blocks high and mid; crouch blocks low | Done | Hold-back guard and low/mid rules [sim] |
| Neutral guard | Blocks standing with no input [wiki Guard] | Built | `neutral_guard` (true/false on the character sheet) [field] |
| Crouch block after a low | Attacker often left in crouch | Missing | `crouch_guard_reaction`, `stance` [field] |
| Special mid | Blocked standing or crouching | Missing | No level value found. Lead: `guard_high` / `guard_low` on the move [field] |
| High crush | High attacks miss crouching bodies | Partial | Highs leave out crouching targets. Crushing during attacks: `body_marks` with `crouching` [binary], or NotHitBy [manual] |
| Low crush | Low attacks miss airborne bodies | Partial | Jump states only. `body_marks` with `airborne` (used in `nj_bound`) |
| Chip damage | 20% on block, in Heat only [wiki Damage] | Done | `tekken_heat.py`, `opponent_health_add` |
| Recoverable health | Part of some damage can be won back | Missing | `health_pools`: `primary`, `reserve`, `charge_rate` [field] |
| Frame advantage, recovery | Set per move | Built | `tekken_recovery.py`, numbers in `03_spec/wavu_paul_recovery.json`; moves without a number end 9 frames before their clip |
| Pushback | Set per move | Partial | One value for all moves in `state_text()` |
| Input buffer | 8 frames [wiki Input buffer] | Built | 8 frames; it only feels right with the real recovery, see above |

### 2.3 Special properties

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Counter hit reactions | Some moves change on counter | Done | `counter_reaction`, from the Wavu notes |
| Counter hit damage | 120% [wiki Attack] | Built | `hit.counter` in `tekken_damage.py` |
| Punish counter | No reliable rule found | Unconfirmed | Decide after a source is found |
| Low parry | d/f; 20 frames standing, 10 from crouch; leads to tornado [wiki Low parry, Parry] | Built | `reversals`; Paul only; stand-in animation; no 10-frame version from crouch |
| Power crush | Absorbs high and mid; loses to lows and throws; armor by about frame 7 [wiki Power crush] | Built | `hit_rules`; b+1+2, db+1+2, Rage Art. No grey health, no freeze |
| Throws | Fast highs, side and back versions | Done | `merge_throws()` |
| Throw breaks | 1, 2 or 1+2; 20 frames, 14 on counter; back throws unbreakable [wiki Throw] | Built | `partner_reaction` on the thrower's state; no shorter window on counter hit |
| Clash | Two attacks cancel | Unconfirmed | Rule not covered in the sources. Engine has `clash` (`priority`, `reaction`) and `on_clash` |
| Perfect-input moves | Stronger version on exact timing | Missing | Edit item 8. Two routes with different `start`/`end` |

### 2.4 Heat and Rage

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Heat timer | 900 frames; burst spends 300 [wiki Heat] | Done | Engager 900, Burst 600 |
| Once per round | Yes | Done | `heat` gauge, max 1 |
| Heat Burst | Armour 7 to 62, works also as a combo extender | Partial | Slow motion, armour and voice built. Extender not built |
| Engagers | Start Heat on hit, +9 | Done | `tekken_heat.py`; five moves |
| Heat Dash | Forward held with an engager in Heat; spends the rest; +5 on block | Done | The game's `_STD` reactions belong to it. Its extra healing is missing |
| Heat Smash | Spends the rest | Done | By request slow motion instead of a cut scene |
| Moves that change in Heat | Any move can: more damage, better on block, a launch, a guard break [wiki, entries `H.`] | Done | `heat_moves` in the mechanics file: a second state `<name>_hot`, taken when the move starts in Heat. All ten of Paul's |
| Guard break | Blocked, but the opponent can't guard again at once | Done | `guard_break` in `heat_moves`: no guard during the block stun, so +12 guarantees a 12-frame move. The game also keeps *neutral* guard off until back is pressed again; ours ends with the stun |
| Timer loss | 2 frames per point of damage on hit, 0.5 on block [wiki Heat] | Done | Taken when Paul's moves connect |
| Heat chip and healing | See 2.2 | Done | `recoverable` function, gauge `recover` |
| Rage threshold | 45 of 190 health, about 24% [wiki Rage] | Done | 25% in `route_tests` |
| Rage damage | +10% [wiki Rage] | Built | In every row of `damage_dealt` |
| Rage Art | Base 55; armor by frame 8; 25% less damage taken [wiki Rage] | Partial | Damage, cinematic and armor built; no 25% reduction. Never checked by hand |

### 2.5 Juggles and combos

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Launch air time | Wiki's "+33a": move length - active frame + 33 frames until the opponent can act | Built | `tekken_launch.py` |
| Relaunch | Some moves launch an airborne opponent again: reaction `aDw_UP_30R` with condition 723 | Built, two per combo (ours) | `RELAUNCH_ROUTE`; Paul: df+4, CS.1, SS.1 |
| Gravity | Falls faster as hits add up | Partial | Normal air hits: FightMan's `18-juggle_flight.ferules`; not compared with Tekken. Not built: `aDw_vertical`, the high pop of SWA.1+2 without a tornado left |
| Air damage scaling | 70, 50, 40, then 30% [wiki Combo] | Built | `tekken_damage.py`, own `air_hits` counter |
| Scaling after a low parry | The parry counts as the launcher: the first hit does 70%, then 50, 40, 30. No page says so; calculated: 6 of Paul's listed low parry combos [wiki Paul combos] come out to the exact point | Built | `parried` in `tekken_damage.py`; tests `combo LP ...`, `low parry ...` |
| Wall scaling | Further 80% [wiki Combo] | Built | `combo.damage.after_wall = 80`; works in the simulator |
| Grounded hit scaling | 80% [wiki Combo] | Built | Opponent stance `lying` |
| Tornado | One extender per combo; does not break walls [wiki Juggle, Stage break] | Built | `tekken_bound.py`, style `tornado` (the user, 27 December 2026); travels 15% of the game's way; the old bound is the other style |
| Combo end | Not needed in Tekken | - | `combo.end` exists [binary] if a safety limit is wanted |

### 2.6 Walls and stages

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Wall splat | High, normal and low versions | Built, one version | `wall_impact`, `wall_hold`, `wall_damage`; engine wall reactions in `32-surface_reactions.ferules` |
| Wall limit | Limited per combo | Partial | `combo.limits.wall = 1` already set |
| Wall crush, blast, bounce | Special wall reactions | Missing | `reaction_routes` with `near_wall`, `wall_contact` [manual] |
| Wall break, balcony | 15 recoverable damage [wiki Stage break] | Built | See 2.6.1. Extra damage comes from the stage, 4 of 100 |
| Floor break | Spike on a breakable floor | No setting found | - |
| Test stage with walls | - | Built | `build_cage.py` (solid walls), `build_dojo.py` (breakable walls and a ledge) |

#### 2.6.1 Wall breaks: the rules, for every Tekken 8 character
| Rule [wiki Stage break, Combo] | Here |
|---|---|
| Only moves with the Balcony Break tag break walls (also balconies) | `wall_break.moves` in the character's mechanics file: 100 each. Take the list from the character's Wavu page |
| Tornado moves don't break walls | left out of the list, also when they carry the tag; next to a wall they splat, and the bound stays available |
| "CH only" tags | left out: the engine has one value per move, for every kind of hit |
| Hard wall: the first splat damages it, the next breaks it; both players' hits count | strength 200 instead of 100 |
| A hit on an opponent already on the wall doesn't break it | the engine does the same |
| 15 damage to recoverable health | 4 of 100 (the user found Tekken's 8 too much), from the stage's damage zone, once per wall and round |
| After a break, hits do 70% (two breaks 60%, three or more 50%) | not built: a fighter can't see that a wall broke |
| Balcony: both land below with a fixed advantage | the opponent falls and ends up lying; the attacker walks after them |
| Heat engagers break walls too | not on the hit that starts Heat: its stagger replaces the knockback |
| Broken walls stay broken | not possible: the engine puts them back every round |

### 2.7 Ground game and states

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Techs | Window about 10 frames; safe for 19 [wiki Tech recovery] | Done | `add_techs()`: 8 frames, safe for 18 |
| Wakeup kicks, rolls, toe and spring kick | Shared by everyone | Done | `add_wakeups()` |
| Kip-up (hold forward while falling) | [wiki Wake-up] | Missing | New landing route |
| Hits on grounded opponents | Set per move | Missing | `hits_down`, `lying_reaction`, `lying_face_down_reaction` |
| Stagger, crumple | Special stuns | Partial | Only the reactions `pick_reaction()` maps to |
| Trip | Falls from being hit while running or stepping | Unconfirmed | No source read |

### 2.8 Match rules

| Mechanic | Status | Evidence |
|---|---|---|
| Rounds, timer | Done | Set in the match scene (the simulator uses 2 wins, 60 s) |
| Health | Done | 100, with Tekken damage scaled by 100/190 (`DAMAGE_SCALE`) |
| Intro, win, lose | Partial | Built, not checked by hand (edit item 9) |

### 2.9 Moves every character shares

| Group | Status |
|---|---|
| Standing jab, crouch jab, crouch kicks, rising kicks | In Paul's list |
| Two standard throws, side and back throws | Done |
| Floor kicks, rolls, techs | Done, both fighters |
| Jumping attacks | Partial (edit item 4) |
| Low parry animation, back-turned attacks, long-range throws (f+1+3, f+2+4) | Missing or not found |
| Running tackle, shoulder, stomp, slide, dive | Unconfirmed; not checked one by one |

---

## 3. The older bound system against ours

**Sources are thin.** The two best fan pages refused automated reading. The rest is marked.

| Question | What is known | Ours |
|---|---|---|
| Which moves | Set per move | Same: 6 states flagged `tornado`, plus d+1+2 and SWA.3,2,1 by hand |
| What it does | Legs bounce up, the juggle continues; no tech [Tekkenpedia] | `tekken_bound.py`: 86 frames, hittable until 84; hits after it pop lower and drift less |
| Once per combo | Yes [search summary of a Tag 2 wiki; page not read] | 240-frame timer on the attacker |
| Floor breaks | In Tekken 6 and Tag 2 a bound move could break the floor, which used up the bound [wiki Stage break] | No floor breaks |
| Body position, face up or down | **Unconfirmed** | One reaction for all |
| Follow-up time | About 0.95 s in the user's Tekken 6 video | Dash into d+4,2,1+2 connects (the user's baseline) |
| Damage scaling after it | **Unconfirmed** | None of its own |
| At the wall | **Unconfirmed** | Not handled |

**Two faults found**
- **A tornado move on a standing opponent uses up the bound.** db+2 on a standing opponent sets the gauge to 240. [sim]
  A bound in the next 4 seconds is then refused. Cause: the "Bound used" event in `state_text()` only checks `landed`.
- **d+1+2 bounds without using it up.** The gauge stays at 0, so a second bound looks possible in the same combo. [sim for the gauge, code for the rest]

A fixed timer can also run out during a long combo, or carry into a new one.

**Better design:** end the limit when the combo ends, not after a set time.
- First choice: `combo.limits` with a `bound` entry, and `combo_use` / `combo_spent_reaction` on each bound move. The names suggest
  exactly this, and `limits.wall` already works that way in FightMan's file. **Behaviour unconfirmed: test it first.**
- Fallback: keep the gauge, set it only when the bound really happens, and clear it when the opponent is free again.

---

## 4. Plan

Sizes: S = one place, M = several places, L = new system. Every phase ends with a rebuild, lint at 0, `regression.py`, then a hand test.
Finish the current edit list first: items 1, 3, 4, 5 and 8 overlap with phases 1 and 4.

### Phase 0: five short engine tests (S)
Build throwaway characters outside the project. Write each answer into `KNOWLEDGE.md`.

| Test | Decides |
|---|---|
| `combo.limits` + `combo_use` | Bound design (phase 1) |
| `guards_by`, `holds_guard` (`neutral_guard = true` does nothing) | Guard (phase 1) |
| `hit_rules` with `refuse` / `enter`; `reversals` | Low parry, power crush (phase 2) |
| A button route inside a thrown state | Throw breaks (phase 2) |
| `health_pools` + `guard_damage` | Recoverable health and chip (phase 3) |

### Phase 1: things that make every test misleading

| Step | Files | Engine features | Size | Test |
|---|---|---|---|---|
| 1a. Grounded hits | `build_spec.py`, `gen_fe.py` | `hits_down`, `lying_reaction` | M | Knock down, then d+4 and db+2 |
| 1b. Bound limit | `gen_fe.py`, `mechanics_paul.json` | See section 3 | S-M | db+2 opener, then a bound; d+1+2, then a second bound |
| 1c. **Built**: tracking and homing | `build_spec.py`, `gen_fe.py` | `turn.phases` | M | Step both ways against f+2 and f+3 |
| 1d. **Built** (`guards_by`, not `neutral_guard`): neutral guard | `assemble_project.py`, `build_dummy.py` | `neutral_guard` | S | Jab an idle opponent |
| 1e. **Built** (`tekken_damage.py`): damage scaling | rules files | `combo.damage.by_hit`, or `air_hit_damage` | S | Health after a fixed combo |

1c needs a tracking value per move. Start with three groups (normal, weak side, homing) and tune by hand.

### Phase 2: core defence

| Step | Files | Engine features | Size | Test | Needs |
|---|---|---|---|---|---|
| 2a. **Built**: Low parry | shared file, `build_dummy.py` | `reversals` or `hit_rules` | M | d/f against a low, a mid and a throw | Phase 0 |
| 2b. **Built**: Power crush | spec flag, `gen_fe.py` | `hit_rules` with frames | M | Absorb a jab; lose to a low | Phase 0 |
| 2c. **Built**: Counter hit +20% | shared file | `damage_taken` or routes | S | Same move, normal and counter | - |
| 2d. **Built**: Throw breaks | `tekken_defence.py` | `partner_reaction` | L | 1, 2 and 1+2 | Phase 0 |
| 2e. Input buffer 8 | `assemble_project.py` | `input_buffer` | S | Strings and punishes by hand | Regression run |

### Phase 3: Heat and Rage

| Step | Engine features | Size | Needs |
|---|---|---|---|
| 3a. Engagers start Heat | `[Event]` with `landed`, `gauge_set` | S | - |
| 3b. Heat Dash | Route on `landed` + gauge | M | 3a |
| 3c. Timer loss when hit or blocking | Gauge `on_hurt`, `on_guard` | S | 3a |
| 3d. Chip and recoverable health | `guard_damage`, `health_pools` | L | Phase 0 |
| 3e. **Built**: Rage +10%, Rage Art armor | AttackMulSet, `hit_rules` | S-M | 2b |

Files: `mechanics_paul.json`, `gen_fe.py`. Test in the simulator (gauges appear in the trace), then by hand.

### Phase 4: walls

| Step | Engine features | Size | Needs |
|---|---|---|---|
| 4a. **Built** (`04_blender/tools/build_cage.py`): test cage, flat floor, eight walls at 4 m, own design | Blender stage import | M | - |
| 4b. **Built**: `simulate.py --stage cage` | Scene `arena` from the stage | S | - |
| 4c. **Built** (`05_generate/tools/tekken_wall.py`): splat, two more hits on the wall, then a drop | `wall_impact`, `wall_hold` | M | 4b |
| 4d. Limits, wall scaling, special reactions | `combo.limits.wall`, `reaction_routes` | M | 4c |
| 4e. **Built** (`wall_break` in the mechanics file, `build_dojo.py`): wall breaks, hard walls, ledge | `wall_durability` + `wall_damage` | L | 4c |

4b can start now: changing the scene's `half_x` was enough to run a match in a small arena. [sim]

### Phase 5: finer points
Crouch levels, back-turned moves, kip-up, jump timing, special mids, crush frames per move, clash. Mostly S-M each.

### Phase 6: shared template
See section 6. Steps 1-3 can be done at any time, because they must not change Paul's output.

---

## 5. What is needed from the user

### Decisions

| # | Question | Recommendation |
|---|---|---|
| 1 | Bound or tornado? | Keep bound, as you asked. Make it a setting, so another ruleset can differ |
| 2 | Should a bound move that starts a combo use up the bound? | No |
| 3 | Should d+1+2 on a standing opponent use it up? | Yes |
| 4 | Which damage scaling? | 70/50/40/30 to start, then tune |
| 5 | Input buffer 8 or 15 frames? | 8 for accuracy; 15 feels easier. Try both |
| 6 | Full Heat, or simple Heat? | 3a-3c first; decide on 3d after playing |
| 7 | Do you want wall and floor breaks? | Splats only for now |

### Assets
- None for phases 0-3.
- The test cage needs a Blender scene of our own: plain walls and an original mat design.
- **A real person's face on the mat:** a photo being public does not give permission to use it. Suggest an original emblem.
- New characters for the template should be original: own model, motions, voice and name.

### Is Tag 2 needed?
**Not to start.** Phase 1b only needs decisions 2 and 3. It would help later, because the rows marked unconfirmed in section 3 have no
good written source. Playing it and filming the screen is enough; nothing has to be taken from the disc.

Useful recordings: practice mode, damage display on, side view, 60 fps if possible.

| # | Record | Answers |
|---|---|---|
| 1 | Launcher, bound move, then nothing (3 times) | Frames until the opponent lies still |
| 2 | Launcher, bound move, second bound move | What the second one does |
| 3 | The same single hit: alone, after a launcher, after a bound | Damage scaling |
| 4 | A bound move as the first hit on a standing opponent, then a launcher and bound | Decision 2 |
| 5 | A bound close to a wall | Wall behaviour |
| 6 | A bound on a breakable floor, then another bound move | Floor break rule |
| 7 | A bound with the opponent face up, then face down | Body position |

Write down the character, moves and damage numbers with each clip.

---

## 6. Template for new characters

**Idea:** one file of shared rules and numbers, one file per character, and one checklist that lint can read.

```
06_mechanics/
  system/system_rules.json        shared numbers and switches
  system/required_moves.json      checklist of states and moves every fighter needs
  characters/<name>.json          that fighter's own data
```

### 6.1 Shared or per character

| Now | Shared | Per character |
|---|---|---|
| `gen_fe.py` | `DAMAGE_SCALE`, `ACTIVE_EXTRA`, `BOUND_FRAMES`, `BOUND_ROUTE`, `MULTI_LENIENCY`, `STRING_DELAY`, `THROW_REACH`, `THROW_MIN_RANGE`, homing look, `DASHES`, `JUMP`, `CROUCH`, `DASH_FROM` | `MOVEMENT_EXTRA`, `CROUCH_EXTRA`, `MOVE_LIST_FROM`, `STANCE_FALLTHROUGH`, `STANCE_SIDESTEP`, `MOTION_ATTACKS` |
| `mechanics_paul.json` | Gauge setup (heat, rage, bound), Heat and Rage limits, side and back throw rules | Move lists, `throw_pairs`, `hit_throws`, `hits_override`, `reactions`, `round_states` |
| `tekken_floor.py` | `TECH_WINDOW`, `INVINCIBLE`, all inputs and timings, `WALL_DOWN` | Clip names only |
| `build_dummy.py` | Low parry, guard and tech rules | The opponent's standing moves |
| Engine rules files | Buffer, air scaling, combo limits, `neutral_guard` | Weight, model, sounds |

### 6.2 `system_rules.json`, example

```json
{
  "damage":   {"health": 190, "air_scaling": [70, 50, 40, 30], "after_wall": 80, "counter": 120},
  "extender": {"type": "bound", "per_combo": 1, "spent_by_standing_hit": false},
  "guard":    {"neutral_guard": true, "chip_percent": 0},
  "parry_low":{"standing_frames": 20, "crouch_frames": 10},
  "power_mode": {"frames": 900, "burst_cost": 300, "chip_percent": 20},
  "comeback": {"health": 0.25, "damage_percent": 110},
  "input":    {"buffer": 8, "string_delay": 8, "multi_leniency": 3},
  "ground":   {"tech_window": 8, "tech_safe_frames": 18}
}
```

These are target values, not today's. For migration, fill the file with today's values first. A character may override a value; lint should list every override.

### 6.3 `required_moves.json`

Each row: role, input, level, allowed start-up range, and whether it is required. Lint reports missing roles.

| Group | Roles |
|---|---|
| Movement | idle, walks, dash, backdash, run, sidesteps, sidewalks, crouch, rise, three jumps, turns |
| Basic attacks | jab, crouch jab, crouch kick, rising kick, launcher, jump attack, running attack, back-turned attack |
| Throws | two front throws, left, right, back, each with a thrown half |
| Defence | stand and crouch guard, low parry, one power crush |
| Ground | techs, stand up, rolls, low and mid wakeup kicks |
| System | burst, engagers, dash, smash, comeback move, one extender |
| Match | intro, win, lose |

Every role may point to the character's own clip or to a neutral shared placeholder. That lets a new character be playable before all its motions exist.

### 6.4 Migration without changing Paul

1. Save a hash of every file in `Projects\Paul` and `Projects\TekkenDummy` after a clean rebuild. **(S)**
2. Move the constants into `system_rules.json` with **today's values**. The tools read them from there. Rebuild; hashes must match. **(M)**
3. Move Paul's constants into his own file. Rebuild; hashes must match. **(M)**
4. Replace names such as `p_pl_` and `paul:` in the tools with values from the character file. Hashes must match. **(M)**
5. Rename `rebuild_paul.py` to a general `rebuild.py <character>`; keep the old name as a shortcut. **(S)**
6. Add `required_moves.json` and the lint check, warnings only at first. **(M)**
7. Only then change values, one at a time, with `regression.py` before and after.
8. Prove it with a small **original** test character: about ten moves, placeholder motions, no code changes allowed. **(L)**

---

## 7. Open questions

- Behaviour of `combo_use`, `combo.limits`, `combo.damage.by_hit`, `health_pools`, `on_break` and `wall_durability`: names only so far.
- Punish counter, clash and trip rules: no source read that settles them.
- Tekken's gravity values: not found.
- Older bound: follow-up time, scaling, body position and wall behaviour.
- The wall tests showed no wall reaction, but whether the opponent actually touched the wall was not measured.
- Heat Dash combo scaling: sources disagree (60% or 70%).

## 8. Sources

wavu.wiki pages: [Heat](https://wavu.wiki/t/Heat), [Damage](https://wavu.wiki/t/Damage), [Guard](https://wavu.wiki/t/Guard), [Attack](https://wavu.wiki/t/Attack),
[Crush](https://wavu.wiki/t/Crush), [Power crush](https://wavu.wiki/t/Power_crush), [Rage](https://wavu.wiki/t/Rage), [Low parry](https://wavu.wiki/t/Low_parry),
[Parry](https://wavu.wiki/t/Parry), [Throw](https://wavu.wiki/t/Throw), [Wake-up](https://wavu.wiki/t/Wake-up), [Tech recovery](https://wavu.wiki/t/Tech_recovery),
[Wall](https://wavu.wiki/t/Wall), [Stage break](https://wavu.wiki/t/Stage_break), [Juggle](https://wavu.wiki/t/Juggle), [Combo](https://wavu.wiki/t/Combo),
[Input buffer](https://wavu.wiki/t/Input_buffer), [Sidestep](https://wavu.wiki/t/Sidestep), [Backdash](https://wavu.wiki/t/Backdash), [Run](https://wavu.wiki/t/Run),
[Jump](https://wavu.wiki/t/Jump), [Crouch](https://wavu.wiki/t/Crouch), [Back turned](https://wavu.wiki/t/Back_turned).
Older bound: [Tekkenpedia](http://eng.tekkenpedia.com/wiki/Bound/). Not readable: the SuperCombo mirror and the BreezeWiki mirror.
Engine: `FightingEngine-Manual.html`, `combat-fields.json`, and error messages in `check_match_playback.exe`.
