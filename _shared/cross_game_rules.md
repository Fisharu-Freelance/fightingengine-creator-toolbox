# When fighters from different games meet

How the rules of two games share one match, so that it stays fair. Written 27 December 2026 for Paul (Tekken 8) and Alice (Bloody Roar Extreme).
**[sim]** = tried in FightingEngine's simulator. **Proposal** = not tried yet.

## Who wins
- An empty health bar wins one **round** [sim]. The match goes to the first with `rounds.wins_required` rounds, 2 by default. That number belongs to the match, not to a
  fighter, so it is always the same for both. With 1, one empty health bar decides the match.
- Falling out of the ring and running out of time also decide a round (manual).
- Health is full in every round, for both. Gauges and variables go back to their start value; nothing we tried survives into the next round [sim].
  A game whose gauge carries over gets a fixed start value instead (Alice: one bar).

## Keeping it fair
Rule 1 was chosen by the user on 27 December 2026; the others are still a proposal.
1. **Match the damage of a normal combo, not only the health bar.** Everybody has 100 health. Each fighter keeps its own game's combo scaling, and each game gets **one factor**
   for all its damage, so a typical good combo costs a similar share of health in every game:
   `damage here = original damage x (100 / original health) x factor`, `factor = Tekken 8's combo share / this game's combo share`.
   - `python _shared/tools/damage_fairness.py` calculates it from `games/<game>/damage_rules.json`. A new game needs only that file. Tekken 8 is the yardstick (factor 1), so Paul doesn't change.
   - The factor belongs to the game, not the fighter: strong and weak fighters of one game stay as far apart as they were.
   - If it falls outside 0.8 to 1.25 the tool limits it and says so. Then the combo you compared is probably not a typical one.
2. **Time is the same.** All games so far run at 60 frames a second, so frame data is copied without conversion.
3. **Own system, own cost.** Heat, Rage, Beast and Hyper stay as in their game, but nobody starts a round with something the original has to earn.
4. **The shared ends of a match are neutral.** Rounds, time, ring size and wall strength come from the stage or the match, never from a fighter.
5. **Compare after the port:** fastest attack, damage of the best combo without gauge, the same with gauge, how far it carries, best attack that is safe on block. If one is far off,
   change the fighter's overall damage first and leave the frame data alone.

### Three scalings compared
Six hits of 20 points each, in the original's own rules:
| | How a combo shrinks | Share of the bar | Factor |
|---|---|---|---|
| Tekken 8 | by number of hits in the air: 100, 70, 50, 40, 30, 30% ... | 34% of 190 | 1 |
| Bloody Roar Extreme | by damage so far: every hit does 100% minus the sum, at least 20% | 37% of 200 | 0.91 |
| Virtua Fighter 5 | by number of hits, softer: 100, 75, 75, 60, 48, 38% ... | 40% of 200 | 0.85 |

- Bloody Roar's scaling punishes **big** hits, Tekken's and Virtua Fighter's punish **many** hits. So no single curve is fair to all; a factor on top works for any curve.
- Equal test hits only compare the rules. Before a port, replace `reference_combo` in the game's file by a real standard combo without gauge (original damage of each hit) and set
  `reference_is_measured` to true. That has not been done for any game yet, so **0.91 for Bloody Roar is provisional**.
- Virtua Fighter 5 is only an example. Its curve comes from a fan article that names no version, and its 200 health is not confirmed.

## Whose rule counts
| Situation | Decided by |
|---|---|
| Damage, combo scaling, hit stun, launch | the attacker's move |
| Does an attack follow a sidestep? | the attacker's move (`turn.phases`) [sim] |
| How to block, dodge, parry | the defender's states |
| Wall wear | the attacker's move (`wall_damage`), against the strength in the stage [sim] |
| Rounds, time, ring | the match and the stage |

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
| Bloody Roar (proposal) | every crash wears the segment down, harder hits more | `"per_damage": 2`: a hit of 25 points takes half a normal wall |

What happens around a break [sim]:
- **Next round:** the engine puts every wall back. We found no setting for that, so Tekken's "stays broken" can't be copied.
- **Wall splat:** no splat on the breaking hit. A hit on a body that already hangs on the wall doesn't break it (as in Tekken 8). A blocked move doesn't either.
- **Free flight stops at the wall:** the wall breaks, but the body drops in front of the gap. The knockdown reaction does fly through, so moves that break a wall in one hit use it on a
  standing opponent within 0.65 m of a wall: `"near_wall": true` on a reaction route (`BREAK_ROUTE` in `gen_fe.py`). In the air there is no such route: a juggled body still stops there.
- **Extra damage:** `wall_damage` never costs health. A damage zone just behind the wall does: `hazards` in stage.json with `only_when_hit` and `uses` 1 (once per round). It belongs to
  the stage, so it is the same for both fighters: 8 of 100, Tekken 8's 15 of 190.
- **The picture** of a wall is an ordinary part of the stage's model and stays. A stage script (`.fes`) hides it: `part.<n>.hidden = 1` once a fighter is behind the wall. Accepted by
  the stage checker, not seen in the editor yet.
- **A drop behind the wall:** floor triangles at a lower height. With a `motions` row (`area`, `knocked`, no `ring_out`) a body knocked over the edge plays `pit_knocked` and the fight goes on below.
  With `ring_out` in that row it loses the round instead (as in Trapped Under Ice, not tried by us).
- **Breaking through the floor itself:** no setting found.

Stage with all of this: `04_blender/tools/build_dojo.py` -> `07_test/stages/Dojo`. Tests: `regression.py --only "paul break"`.
