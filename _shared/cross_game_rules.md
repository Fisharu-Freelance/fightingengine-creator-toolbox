# When fighters from different games meet

How the rules of two games share one match, so that it stays fair. Examples: Paul (Tekken 8) and Alice (Bloody Roar Extreme).
**[sim]** = tried in FightingEngine's simulator. **Proposal** = not tried yet.

## Who wins
- An empty health bar wins one **round** [sim]. The match goes to the first with `rounds.wins_required` rounds, 2 by default. That number belongs to the match, not to a
  fighter, so it is always the same for both. With 1, one empty health bar decides the match.
- Falling out of the ring and running out of time also decide a round (manual).
- Health is full in every round, for both. Gauges and variables go back to their start value; nothing we tried survives into the next round [sim].
  A game whose gauge carries over gets a fixed start value instead (Alice: one bar).

## Keeping it fair
That is the **Fisharu Fairness System**: `_shared/fairness/README.md`.

## Whose rule counts
| Situation | Decided by |
|---|---|
| Damage, combo scaling, hit stun, launch | the attacker's move |
| Does an attack follow a sidestep? | the attacker's move (`turn.phases`) [sim] |
| How to block, dodge, parry | the defender's states |
| Wall wear | the attacker's move (`wall_damage`), against the strength in the stage [sim] |
| Rounds, time, ring | the match and the stage |

## Breaking throws
Every fighter breaks a throw with the buttons of its own game (user, 28 December 2026; will be iterated on). Three settings, no code:

| To change | Edit | Rebuild |
|---|---|---|
| Which button of a character counts as Tekken's 1 or 2 (both = 1+2) | `throw_break` under `sheet` in `characters/<name>/recipe.json`: `{"1": "P", "2": "K"}`. Without it: the buttons 1 and 2 | that character |
| Which break a throw needs | `throw_breaks.buttons` in `06_mechanics/mechanics_paul.json`: `"1"`, `"2"`, `"1+2"`, `"1 or 2"` | Paul, dummy |
| How long there is time | `throw_breaks.frames` for all, or `{"break": "1+2", "frames": 14}` on one throw | Paul, dummy |

Bloody Roar: P = 1, K = 2, P+K = 1+2, either for the generic throws. How it works: a character publishes its two buttons as the gauges `break_one` and `break_two`
(`break_buttons()` in `tekken_defence.py`); the thrower reads those, because it can read the opponent's gauges and buttons but not its variables. FightMan has no such gauges and uses 1 and 2.

## Walls that break
FightingEngine has them, though its manual doesn't say so [sim]:
- `arena.walls` = `[[x1, z1, x2, z2], ...]`, `arena.wall_durability` = one number per wall (0 = never breaks), `arena.min_wall_break_damage` = least wear per crash.
- Every crash into the wall costs the larger of the move's `wall_damage` and `min_wall_break_damage`. When the strength is used up, the wall is gone and the body flies through;
  there is no wall splat on that hit. `wall_damage` took no extra health in our test.
- Leave `min_wall_break_damage` at 0. Otherwise every move breaks walls and the fighters lose their own logic.

So each fighter has its own logic, on shared walls: **a normal wall holds 100, a hard wall 200**. The generator writes `wall_damage` from `wall_break` in the
character's mechanics file, in one of two ways (or both, single moves win):
| | Original | Setting |
|---|---|---|
| Tekken 8 (built, Paul) | certain moves break a wall, the others splat; hard walls need two such hits | `"moves": {"<state>": 100, ...}`, everything else 0 |
| Bloody Roar (built, Alice) | every crash wears the segment down, harder hits more | `wall_per_damage` in `bre_system.py`: 5 x power x factors |

What happens around a break [sim]:
- **Next round:** the engine puts every wall back. We found no setting for that, so Tekken's "stays broken" can't be copied.
- **Wall splat:** no splat on the breaking hit. A hit on a body that already hangs on the wall doesn't break it (as in Tekken 8). A blocked move doesn't either.
- **Free flight stops at the wall:** the wall breaks, but the body drops in front of the gap. The knockdown reaction does fly through, so moves that break a wall in one hit use it on a
  standing opponent within 0.65 m of a wall: `"near_wall": true` on a reaction route (`BREAK_ROUTE` in `gen_fe.py`). In the air there is no such route: a juggled body still stops there.
- **Extra damage:** `wall_damage` never costs health. A damage zone just behind the wall does: `hazards` in stage.json with `only_when_hit` and `uses` 1 (once per round). It belongs to
  the stage, so it is the same for both fighters: now 4 of 100 (Tekken 8's own 15 of 190 would be 8; the user found that too much).
- **The picture** of a wall is an ordinary part of the stage's model and stays. A stage script (`.fes`) hides it: `part.<n>.hidden = 1` once a fighter is behind the wall. Accepted by
  the stage checker, not seen in the editor yet.
- **A drop behind the wall:** floor triangles at a lower height. With a `motions` row (`area`, `knocked`, no `ring_out`) a body knocked over the edge plays `pit_knocked` and the fight goes on below.
  With `ring_out` in that row it loses the round instead (as in Trapped Under Ice; ours: School Roof, `ring_out=True` in `stage_designs.py`, drop deeper than 2.5 m so nobody follows).
- **Breaking through the floor itself:** no setting found.

Stage with all of this: `04_blender/tools/build_dojo.py` -> `07_test/stages/Dojo`. Tests: `regression.py --only "paul break"`.
