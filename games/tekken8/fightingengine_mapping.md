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
| `gen_fe.py` | `DAMAGE_SCALE`, `ACTIVE_EXTRA`, `TORNADO_FRAMES`, `TORNADO_ROUTE`, `MULTI_LENIENCY`, `STRING_DELAY`, `THROW_REACH`, `THROW_MIN_RANGE`, homing look, `DASHES`, `JUMP`, `CROUCH`, `DASH_FROM` | `MOVEMENT_EXTRA`, `CROUCH_EXTRA`, `MOVE_LIST_FROM`, `STANCE_FALLTHROUGH`, `STANCE_SIDESTEP`, `MOTION_ATTACKS` |
| `mechanics_paul.json` | Gauge setup (heat, rage, tornado), Heat and Rage limits, side and back throw rules | Move lists, `throw_pairs`, `hit_throws`, `hits_override`, `reactions`, `round_states` |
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

Engine: `FightingEngine-Manual.html`, `combat-fields.json`, and error messages in `check_match_playback.exe`.
