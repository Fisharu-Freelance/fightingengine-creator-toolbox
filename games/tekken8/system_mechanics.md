# Tekken 8: historical system-mechanics notes (audit required)

This document is a historical, Paul-oriented working inventory of Tekken 8 rules and engine mappings. Its source inventory and verification labels have not been comprehensively re-audited. “Built” describes a prior simulator/code claim only; user-confirmed hands-on results are tracked in `characters/paul/edit_list.md`. Use the [fresh audit handoff](../../_shared/audits/tekken8_system_mechanics_handoff.md) to restart the rules-to-sources-to-tests crosswalk.

**Sources:** **[wiki]** wavu.wiki, page named (check a number on the page before relying on it); **[sim]** played in the simulator; **[field]** the name is in `combat-fields.json`, not tried;
**[manual]** the engine manual; **[binary]** only in the engine's error messages. **Unconfirmed** = no good source, or not tested.

## 1. What is missing
Historical, incomplete audit snapshot. Its claim of a complete Wavu Mechanics inventory is not verified: the source-page archive and a page-by-page/subpage crosswalk do not exist yet, and several entries mix game rules, Paul implementation, and simulator/editor evidence. Do not use this document alone to claim complete mechanics coverage or import readiness. Start a fresh audit from [`../../_shared/audits/tekken8_system_mechanics_handoff.md`](../../_shared/audits/tekken8_system_mechanics_handoff.md); Paul-specific implementation follow-up remains in `characters/paul/edit_list.md`.

Everything the sources give a rule for is built for Paul, except:
1. **Back turned:** leaving the crouching turn with f or b. The generic back-turned u/f+2 is separately specified by Wavu (18 damage, i44~46), but its falling-punch clip/route is not present in the current Paul spec; ordinary standing u/f+2 is a different move and is already built.
2. **Clean hits:** Eigetsu (`FC.df+4` from full crouch, or `DPD.df+4` from Deep Dive), spec state `p_pl_hadoh_3rk`, is configured with Wavu's values: 17 damage inside 1 m, 20 outside ([Paul movelist, oldid 63887](https://wavu.wiki/w/index.php?title=Paul_movelist&oldid=63887)). The focused simulator cases used the Deep Dive route but did not establish the expected damage; investigate the test input/route before treating it as verified. Editor confirmation remains pending.
3. **Takedown (crouching 1+2):** the just-frame reversal and arm-lock route out of the third punch. The sourced route uses 1+2 after the third hit; the current implementation only has the basic follow-up/escape branches. Verify support for the timed input sequence before implementing. Tekken 8 has no running tackle: every way into `tac02xk` is the crouching 1+2.
4. **Heat:** some knockdowns push further or last longer in Heat (reactions `_EX_heat`, `_EX_short`); raw Tekken 8 reaction data is unavailable in this clone, so these variants remain source-blocked.
5. **Walls and floors:** floor-break rules are documented by [wiki Stage break], and Paul's SWA.1 has a Floor Break tag in the Paul movelist. Stage-trigger implementation is not established by that source and remains unverified. Wall crush remains source-blocked; wall blast/bound and post-break scaling are documented on [wiki Stage break] but not yet proven in the engine.
6. **Clash, trip and punish counter:** no source read that settles the Tekken 8 rules; implementation remains blocked pending evidence.

Left out on purpose: Special Style (automatic combos), Ranked, Training mode.

---

## 2. Status of every mechanic

Historical row labels: **Done**, **Partial**, **Missing**, **No setting found**. Their evidence is not consistently current or independently rechecked; do not interpret "Done" / "Built" as verified game-rule equivalence. The new audit must distinguish source coverage, implementation presence, focused simulator result, and editor/manual confirmation.

### 2.1 Movement

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Walk | Forward, back | Built | Paul's clips: `REBIND` in `assemble_project.py` |
| Dash, run | f,f; hold for a run; running moves need about 32 frames [wiki Run] | Built, no tackle | `tekken_run.py`: slide and dive after the run-up, shoulder and stomp after a longer one; too short a run-up gives the standing move [sim] |
| Backdash | b,b; stays in standing guard; cannot repeat into itself [wiki Backdash] | Built | Guards for its whole length (`GUARD_STATES`); test `paul level backdash ...` |
| Backdash cancel (KBD) | Cancel through d/b | Done | `movement_extra()`; checked earlier in the simulator |
| Sidestep, sidewalk | Tap or tap then hold; side moves start about frame 10 [wiki Sidestep] | Built | Can be cut short by another step from frame 15. FightMan's step also has `evasion.frames = 9` |
| Crouch levels | Half crouch at 6 frames, full at 11 [wiki Crouch] | Built | Down up to 7 frames = sidestep; while rising moves from frame 6, full crouch from 11 |
| While rising | 6 frames from full crouch [wiki Crouch] | Done | First 5 rising frames, `movement_routes()` |
| Instant while rising | Same, as fast as possible | Unconfirmed | Not in the baseline as its own test |
| Crouch dash | Character specific | Done | `extra_commands` (qcf), `add_motion_attacks()` |
| Jumps | Airborne from frame 9 [wiki Jump]. Jump tween: a move started during the first 8 frames comes out as if from the ground | Built | Jump attacks in all directions, low crush from frame 9; tween and wall jump attack in `tekken_run.py` [sim] |
| Back-turned | No guard until turned, about 6-7 frames [wiki Back turned] | Partial | 11 generic attacks, 1+3 / 2+4, turns with f, b, d/f, d/b, crouch with d: `tekken_back_turned.py`. Missing from the generic clip routes: back-turned u/f+2, specified as 18 damage and i44~46 [Wavu Back turned, oldid 64283]. |
| Tracking | Each move follows a step to one side, or not | Built, not per side | `turn.phases` (rate, cone, budget, `lose_evading`). A step was hit by f+3 and by f+2 [sim] |
| Homing | Catches both sides | Built | Trail only, `homing_effects()`. FightMan's `high_kick` shows a full setting: cone 360, `lose_evading` false |

### 2.2 Guard and hit levels

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Stand and crouch guard | Back blocks high and mid; crouch blocks low | Done | Hold-back guard and low/mid rules [sim] |
| Neutral guard | Blocks standing with no input [wiki Guard] | Built | `guards_by = state` with `holds_guard`; the engine's `neutral_guard` field does nothing [sim] |
| Moves that end crouching | Transition 0x8002 in the game's data: while rising moves come out right after them | Built | `recover_crouching` in the mechanics file |
| Special low (sl, 41f) | Blocked standing and crouching; can be low parried, jumped over and absorbed by a power crush. db+1, d+2. d+1 is a normal mid [data] | Built | `special_lows()` in `tekken_defence.py`: a mid with a low twin |
| Clean hit | A rule for every character: some moves are better when they connect close up. Range, damage, advantage, launch and restrictions differ per move, so every character needs a list of his own: search "Clean Hit" on his Wavu movelist (range = up to where it is clean) [wiki movelists]. Paul: qcf+2 (also in Heat), qcb+2, d+4, qcf+3, DPD.df+4 | Partial | `clean_hits` in the mechanics file; `measure_clean_hits.py` finds the distances; DPD.df+4 needs a fresh build and simulator/editor check |
| High crush | High attacks miss a crouching state; the hit test is left out, not just evaded [wiki State] | Built | Frames from the game's status (`vuln`, property 0x81FC): `add_crush.py`; engine: `body_marks` with `crouching`. Checked against Wavu's `cs` tags |
| Low crush | Low attacks miss a jumping state; any other hit floats [wiki State, Float] | Built | Airborne frames from the game, end of the low crush from Wavu's `js`/`fs` tags; engine: `airborne` mark and `NotHitBy` low; also on jumps |
| Chip damage | 20% on block, in Heat only [wiki Damage] | Done | `tekken_heat.py`, `opponent_health_add` |
| Recoverable health | Part of some damage can be won back | Built | `recoverable()` in `tekken_heat.py`: 70% of the damage taken in the air, won back by hitting |
| Frame advantage, recovery | Set per move | Built | `tekken_recovery.py`, numbers in `03_spec/wavu_paul_recovery.json`; moves without a number end 9 frames before their clip |
| Pushback | Set per move | Partial | One value for all moves in `state_text()` |
| Input buffer | 8 frames [wiki Input buffer] | Built | 8 frames; it only feels right with the real recovery, see above |

### 2.3 Special properties

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Counter hit reactions | Some moves change on counter | Done | `counter_reaction`, from the Wavu notes |
| Counter hit damage | 120% [wiki Attack] | Built | `hit.counter` in `tekken_damage.py` |
| Punish counter | No reliable rule found | Unconfirmed | Decide after a source is found |
| Low parry | d/f; 20 frames standing, 10 from crouch; leads to tornado [wiki Low parry, Parry] | Built | `reversals`; Paul only; stand-in animation |
| Attack reversal | b+1+3 or b+2+4 parries frames 5-12, 25 damage; can't be broken in Tekken 8 [wiki Parry] | Built | `attack_reversal()` in `tekken_defence.py`. The game picks one of four throws by the limb; here one for highs, one for mids. Also catches knees and elbows, which the game doesn't |
| Pushback | Per move, for hit, block and counter hit | Built | `03_spec/tools/add_push.py` reads metres and frames from the game; `pushback()` in `gen_fe.py`; within 5 cm of the game on 10 moves |
| Power crush | Absorbs high and mid; loses to lows and throws; armor by about frame 7 [wiki Power crush] | Built | `hit_rules`; b+1+2, db+1+2, Rage Art, Heat Burst (frames 7 to 62) |
| Throws | Fast highs, side and back versions | Done | `merge_throws()` |
| Throw breaks | 1, 2 or 1+2; 20 frames, 14 on counter; back throws unbreakable [wiki Throw] | Built | `partner_reaction` on the thrower's state; 14 frames on counter hit, ours: 1 or 2 for normal throws, 1+2 for command throws (`_shared/throw_breaks.md`), armoured opponents can't break (`counter_frames`, `lock_out`). A parrying opponent can't break either (gauge `armour` during the parry) [wiki Parry] |
| Clash | Two attacks cancel | Unconfirmed | Tekken 8-specific rule and implementation are not established in the sources reviewed. Engine has `clash` (`priority`, `reaction`) and `on_clash` |
| Perfect-input moves | Stronger version on exact timing | Built | `PERFECT`, `EXACT` in `build_spec.py`; a missed window gives the ordinary version |

### 2.4 Heat and Rage

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Heat timer | 900 frames; burst spends 300 [wiki Heat] | Done | Engager 900, Burst 600 |
| Once per round | Yes | Done | `heat` gauge, max 1 |
| Heat Burst | Armour 7 to 62, works also as a combo extender | Done | Slow motion, armour, voice. On an airborne opponent `air_route` gives it the game's own flight (reaction `aDw_ZB_AO`: 67 frames to the floor, 0.69 m); `reach_up` makes it reach juggled bodies |
| Engagers | Start Heat on hit, +9 | Done | `tekken_heat.py`; five moves |
| Heat Dash | Forward held with an engager in Heat; spends the rest; +5 on block | Done | The game's `_STD` reactions belong to it. It heals too (`tekken_heat.py`) |
| Heat Smash | Spends the rest | Done | By request slow motion instead of a cut scene |
| Moves that change in Heat | Any move can: more damage, better on block, a launch, a guard break [wiki, entries `H.`] | Done | `heat_moves` in the mechanics file: a second state `<name>_hot`, taken when the move starts in Heat. All ten of Paul's |
| Guard break | Blocked, but the opponent can't guard again at once | Done | `guard_break` in `heat_moves`: no guard during the block stun, so +12 guarantees a 12-frame move. The game also keeps *neutral* guard off until back is pressed again; ours ends with the stun |
| Timer loss | 2 frames per point of damage on hit, 0.5 on block [wiki Heat] | Done | Taken when Paul's moves connect |
| Heat chip and healing | See 2.2 | Done | `recoverable` function, gauge `recover` |
| Rage threshold | 45 of 190 health, about 24% [wiki Rage] | Done | 25% in `route_tests` |
| Rage damage | +10% [wiki Rage] | Built | In every row of `damage_dealt` |
| Rage Art | Base 55; armor by frame 8; 25% less damage taken [wiki Rage] | Built | `rage_art()` in `tekken_heat.py`: `DefenceMulSet` during the armour, clears the grey health |

### 2.5 Juggles and combos

| Mechanic | Rule in short | Status | Evidence and engine support |
|---|---|---|---|
| Launch air time | Wiki's "+33a": move length - active frame + 33 frames until the opponent can act | Built | `tekken_launch.py` |
| Relaunch | Some moves launch an airborne opponent again: reaction `aDw_UP_30R` with condition 723 | Built, two per combo (ours) | `RELAUNCH_ROUTE`; Paul: df+4, CS.1, SS.1 |
| Gravity | Falls faster as hits add up | Partial | Normal air hits: FightMan's `18-juggle_flight.ferules`; not compared with Tekken. Not built: `aDw_vertical`, the high pop of SWA.1+2 without a tornado left |
| Strong Aerial Tailspin | Spins an airborne opponent up for a follow-up, two per combo, a third pushes far away; its own count, separate from the tornado [wiki Attack]. In the data: hit condition 723 (airborne), value 20, reaction `aDw_drill_L` | Built | `tekken_tailspin.py`; Paul only on DPD.1. Held longer (hittable 72 frames instead of 48) so that running 2 connects |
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
| Wall limit | Limited per combo | Built | Two splats, the second only with moves under `resplat` (`wall_splats` in the Fairness System) |
| Wall crush, blast, bounce | Wall blast/bound are stage-specific; blast causes pushback and bound, wall bound bounds to the opposite side without pushback [wiki Stage break] | Unverified | Wavu documents wall blast/bound and post-break scaling; engine support has not been demonstrated. Wall crush still has no source in the pages reviewed |
| Wall break, balcony | 15 recoverable damage [wiki Stage break] | Built | See 2.6.1. Extra damage comes from the stage, 4 of 100 |
| Floor break | Spike on airborne opponent, slam, or move with floor-break property; trigger costs 15 recoverable damage [wiki Stage break] | Unverified | Wavu documents the game rule; engine setting/support not found, and Paul SWA.1's Floor Break tag is not yet demonstrated in a stage |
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
| Kip-up (hold forward while falling) | A kick, i28-31, 4 damage, 45 frames; a tap gives the normal tech [wiki Wake-up] | Built | `add_kip_up()` in `tekken_floor.py` |
| Takedown | Crouching 1+2: punches 5, 5, 5, 15 or arm lock 25; 1+2 within 9 frames escapes, later 1 or 2 against the punch, 1+2 against the arm lock; the arm-lock route can be entered after punch 3 with 1+2 [Wavu Paul movelist, oldid 63887] | Partial | Basic takedown and listed escapes are in `tekken_tackle.py`; reversal and third-punch arm-lock input sequence are explicitly left out pending implementation and tests |
| Hits on grounded opponents | Set per move (L, M on the wiki) | Built | `ground` in the spec, `hits_down`, `floor_reach()`; spins and flips: `floor_hits` |
| Stagger, crumple | Special stuns | Partial | Only the reactions `pick_reaction()` maps to |
| Trip | Falls from being hit while running or stepping | Unconfirmed | No source read |

### 2.8 Match rules

| Mechanic | Status | Evidence |
|---|---|---|
| Rounds, timer | Done | Set in the match scene (the simulator uses 2 wins, 60 s) |
| Health | Done | 100, with Tekken damage scaled by 100/190 (`DAMAGE_SCALE`) |
| Intro, win, lose | Built | Not checked by hand |

### 2.9 Moves every character shares

| Group | Status |
|---|---|
| Standing jab, crouch jab, crouch kicks, rising kicks | In Paul's list |
| Two standard throws, side and back throws | Done |
| Floor kicks, rolls, techs | Done, both fighters |
| Jumping attacks | Built |
| Low parry animation | Missing: no parry clip in the exports |
| Long-range throws (f+1+3, f+2+4) | Not found in our data; to check |
| Running tackle, shoulder, stomp, slide, dive | Done except the tackle |

---

## 3. Tornado (our bound): Tekken 8 is the baseline
Rule (user, 2026-12-28): behaviour, limits and wall rules come from Tekken 8. The bound of Tekken 6 and Tag 2 is not a model for Paul; when a fighter from one of those games is
imported, that game's own data goes into its own `games/<game>/` folder.

| Question | Tekken 8 | Ours |
|---|---|---|
| Per combo | one | one; only counted when it really happens, free again with the next combo |
| Walls | doesn't break them | same; next to a wall the splat comes first and the tornado stays available |
| Animation | the game's own clip | same clip (`tekken_bound.py`, style `tornado`) |
| Travel | carries far | 15% of it, so that a combo from round start doesn't reach the ring edge (user) |

---

## 4. Template for new characters (designed, not built)
The user wants templates for system rules and required moves, so that rules are easy to adjust and the common attributes of a fighter easy to repeat.

**Idea:** one file of shared rules and numbers, one file per character, and one checklist that lint can read.

```
06_mechanics/
  system/system_rules.json        shared numbers and switches
  system/required_moves.json      checklist of states and moves every fighter needs
  characters/<name>.json          that fighter's own data
```

### 4.1 Shared or per character

| Now | Shared | Per character |
|---|---|---|
| `gen_fe.py` | `DAMAGE_SCALE`, `ACTIVE_EXTRA`, `BOUND_FRAMES`, `BOUND_ROUTE`, `MULTI_LENIENCY`, `STRING_DELAY`, `THROW_REACH`, `THROW_MIN_RANGE`, homing look, `DASHES`, `JUMP`, `CROUCH`, `DASH_FROM` | `MOVEMENT_EXTRA`, `CROUCH_EXTRA`, `MOVE_LIST_FROM`, `STANCE_FALLTHROUGH`, `STANCE_SIDESTEP`, `MOTION_ATTACKS` |
| `mechanics_paul.json` | Gauge setup (heat, rage, bound), Heat and Rage limits, side and back throw rules | Move lists, `throw_pairs`, `hit_throws`, `hits_override`, `reactions`, `round_states` |
| `tekken_defence.py` | How throw breaks, low parry, power crush, special lows, clean hits and crouching recovery work | Which moves: `throw_breaks`, `power_crush`, `special_lows`, `clean_hits` (range, damage, advantage, restrictions per move), `recover_crouching` in `mechanics_<name>.json` |
| `tekken_floor.py` | `TECH_WINDOW`, `INVINCIBLE`, all inputs and timings, `WALL_DOWN` | Clip names only |
| `build_dummy.py` | Low parry, guard and tech rules | The opponent's standing moves |
| Engine rules files | Buffer, air scaling, combo limits, `neutral_guard` | Weight, model, sounds |

### 4.2 `system_rules.json`, example

```json
{
  "damage":   {"health": 190, "air_scaling": [70, 50, 40, 30], "after_wall": 80, "counter": 120},
  "extender": {"type": "tornado", "per_combo": 1, "spent_by_standing_hit": false},
  "guard":    {"neutral_guard": true, "chip_percent": 0},
  "parry_low":{"standing_frames": 20, "crouch_frames": 10},
  "power_mode": {"frames": 900, "burst_cost": 300, "chip_percent": 20},
  "comeback": {"health": 0.25, "damage_percent": 110},
  "input":    {"buffer": 8, "string_delay": 8, "multi_leniency": 3},
  "ground":   {"tech_window": 8, "tech_safe_frames": 18}
}
```

These are target values, not today's. For migration, fill the file with today's values first. A character may override a value; lint should list every override.

### 4.3 `required_moves.json`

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

### 4.4 Migration without changing Paul

1. Save a hash of every file in `Projects\Paul` and `Projects\TekkenDummy` after a clean rebuild. **(S)**
2. Move the constants into `system_rules.json` with **today's values**. The tools read them from there. Rebuild; hashes must match. **(M)**
3. Move Paul's constants into his own file. Rebuild; hashes must match. **(M)**
4. Replace names such as `p_pl_` and `paul:` in the tools with values from the character file. Hashes must match. **(M)**
5. Rename `rebuild_paul.py` to a general `rebuild.py <character>`; keep the old name as a shortcut. **(S)**
6. Add `required_moves.json` and the lint check, warnings only at first. **(M)**
7. Only then change values, one at a time, with `regression.py` before and after.
8. Prove it with a small **original** test character: about ten moves, placeholder motions, no code changes allowed. **(L)**

---

## 5. Open questions
- Punish counter, clash and trip: no source read that settles the rule. Engine side: `clash` (`priority`, `reaction`), `on_clash` [field].
- Tekken's gravity values: not found.
- Heat Dash combo scaling: sources disagree (60% or 70%).

## 6. Sources

wavu.wiki pages: [Heat](https://wavu.wiki/t/Heat), [Damage](https://wavu.wiki/t/Damage), [Guard](https://wavu.wiki/t/Guard), [Attack](https://wavu.wiki/t/Attack),
[Crush](https://wavu.wiki/t/Crush), [Power crush](https://wavu.wiki/t/Power_crush), [Rage](https://wavu.wiki/t/Rage), [Low parry](https://wavu.wiki/t/Low_parry),
[Parry](https://wavu.wiki/t/Parry), [Throw](https://wavu.wiki/t/Throw), [Wake-up](https://wavu.wiki/t/Wake-up), [Tech recovery](https://wavu.wiki/t/Tech_recovery),
[Wall](https://wavu.wiki/t/Wall), [Stage break](https://wavu.wiki/t/Stage_break), [Juggle](https://wavu.wiki/t/Juggle), [Combo](https://wavu.wiki/t/Combo),
[Input buffer](https://wavu.wiki/t/Input_buffer), [Sidestep](https://wavu.wiki/t/Sidestep), [Backdash](https://wavu.wiki/t/Backdash), [Run](https://wavu.wiki/t/Run),
[Jump](https://wavu.wiki/t/Jump), [Crouch](https://wavu.wiki/t/Crouch), [Back turned](https://wavu.wiki/t/Back_turned).
Engine: `FightingEngine-Manual.html`, `combat-fields.json`, and error messages in `check_match_playback.exe`.
