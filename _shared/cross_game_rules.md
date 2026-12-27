# When fighters from different games meet

How the rules of two games share one match, so that it stays fair. Written 27 December 2026 for Paul (Tekken 8) and Alice (Bloody Roar Extreme).
**[sim]** = tried in FightingEngine's simulator. **Proposal** = not tried yet.

## Who wins
- An empty health bar wins one **round** [sim]. The match goes to the first with `rounds.wins_required` rounds, 2 by default. That number belongs to the match, not to a
  fighter, so it is always the same for both. With 1, one empty health bar decides the match.
- Falling out of the ring and running out of time also decide a round (manual).
- Health is full in every round, for both. Gauges and variables go back to their start value; nothing we tried survives into the next round [sim].
  A game whose gauge carries over gets a fixed start value instead (Alice: one bar).

## Keeping it fair (proposal)
1. **Health is 100 for everybody.** Convert damage as a share of the original's full bar: Tekken 8 damage / 1.9 (190 health), Bloody Roar damage / 2 (200 health).
2. **Time is the same.** All games so far run at 60 frames a second, so frame data is copied without conversion.
3. **Own system, own cost.** Heat, Rage, Beast and Hyper stay as in their game, but nobody starts a round with something the original has to earn.
4. **The shared ends of a match are neutral.** Rounds, time, ring size and wall strength come from the stage or the match, never from a fighter.
5. **Compare after the port:** fastest attack, damage of the best combo without gauge, the same with gauge, how far it carries, best attack that is safe on block. If one is far off,
   change the fighter's overall damage first and leave the frame data alone.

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

So each fighter can have its own logic, on a shared wall with strength 100:
| | Original | Here (proposal) |
|---|---|---|
| Tekken 8 | certain moves break a wall, the others splat; hard walls need several hits | `wall_damage` 100 on those moves (50 for walls meant to be hard), 0 on the rest |
| Bloody Roar | every crash wears the segment down, harder hits more | `wall_damage` on every move, in proportion to its power |

Not tested: whether the picture of the wall disappears, whether it is back in the next round, ring out through the gap.
