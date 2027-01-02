# Mechanics you can reuse

What is already built, how to switch it on for another fighter, and what still ties it to the first game. Any fighter may use any row, whatever game it comes from.
Settings are sections of the character's mechanics file (`06_mechanics/mechanics_<name>.json`). The numbers of each game are in `games/<game>/system_mechanics.md`.

**Reuse:** *ready* = fill in the setting. *adapt* = the technique works, but names, clips or inputs in the code are Tekken's. All of them work in the simulator; few are confirmed by hand.

| Mechanic | Setting | Code | Reuse |
|---|---|---|---|
| Which moves break walls, or wear by damage | `wall_break`: `moves`, `per_damage` | `wall_wear()` in `gen_fe.py` | ready |
| Damage size for a new game | `games/<game>/damage_rules.json`, `_shared/fairness/settings.json` | `_shared/fairness/` | ready |
| Following a sidestep, homing | `tracking` | `tracking()` in `gen_fe.py` | ready |
| Armour while attacking | `power_crush` | `tekken_defence.py` | ready |
| High and low crush, frame by frame | `body` in the spec | `crush()` in `gen_fe.py`; frames: `add_crush.py` (Tekken 8), `body_frames.csv` (Bloody Roar) | ready |
| Second wall splat per combo | `resplat`; limit `wall_splats` | `gen_fe.py`, `_shared/fairness/` | ready |
| Damage scaling by number of hits, after a wall, on the floor, on counter hit | `damage_scaling` | `tekken_damage.py` | ready |
| Damage scaling by damage so far | - | `br_sum` in `games/bloody_roar_extreme/tools/bre_system.py` | adapt: built for Alice |
| Early input after block and hit | `input_buffer` | `tekken_input.py` | ready |
| Throws, throw breaks | `throws`, `throw_pairs`, `throw_breaks` | `gen_fe.py`, `tekken_defence.py` | adapt: buttons |
| Low parry | `low_parry` | `tekken_defence.py` | adapt: input d/f |
| Guard without a button | - | `neutral_guard()` in `tekken_floor.py` | ready; leave out for games with a guard button |
| Guard button, just-timed guard | - | fields in `KNOWLEDGE.md` and `games/bloody_roar_extreme/system_mechanics.md` | tried only [sim] |
| Wall splat, hits on the wall | - | `tekken_wall.py` | adapt: clip and heights at the top |
| Knocked off a ledge, walking off one | - | `add_ledges()` in `tekken_floor.py` | ready |
| Tornado, one per combo | `tornado` on the move | `tekken_tornado.py` | adapt: clip |
| Air time per launcher, relaunches | `launch_air_time`, `relaunch` | `tekken_launch.py`, `RELAUNCH_ROUTE` in `gen_fe.py` | ready where the advantage on hit is known |
| Recovery and stun per move, stance blending in | `recovery` | `tekken_recovery.py`, `03_spec/wavu_paul_recovery.json` | ready where recovery and advantage are known |
| Turned, flipped or rolled by hits on the floor | `floor_hits` | `add_floor_hits()` in `tekken_floor.py` | adapt: clips |
| Wall splat before tornado | `tornado` on the move | `SPLAT_FIRST`, `SPLAT_AIR` in `gen_fe.py` | ready |
| Spin in the air | `tailspin` | `tekken_tailspin.py` | adapt: clip |
| Wakeup options, techs | - | `tekken_floor.py` | adapt: clips and inputs |
| Timed power mode with gauge, recoverable health, slow motion | `heat_rules`, `gauges` | `tekken_heat.py` | adapt: state names |
| Stage with breakable walls, damage zone, ledge | top of the file | `04_blender/tools/build_dojo.py` | ready |

From KOF: Maximum Impact, none tried here yet (rules: `games/kof_maximum_impact/system_mechanics.md`): guard gauge with guard break; guard cancel for a stock; chains only after contact; counter hit only in set windows; air reset or juggle per attack; hop by a short tap.

## When you add a mechanic
1. Read the values from the mechanics file; no fighter's state names in the code. An unknown name in the setting must stop the build.
2. Put the game's numbers and sources in `games/<game>/system_mechanics.md`, the engine facts in `KNOWLEDGE.md`, and a row here.
3. Add a test to `07_test/tools/regression.py`.
