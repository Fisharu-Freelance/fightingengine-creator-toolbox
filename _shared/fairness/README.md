# Fisharu Fairness System 1.0

Lets fighters from different games meet on equal terms. Every fighter keeps its own game's combo rules; the system only sets how big the damage is.
Factors for new fighters are calculated when they are built. You can change every number and rebuild.

## The rules
1. **Match combo damage, not health bars** (the user's choice, 27 December 2026). Everybody has 100 health. Each game gets one factor for all its damage, so that a normal
   good combo costs a similar share of health in every game. Tekken 8 is the yardstick with factor 1.
   `damage here = original damage x (100 / original health) x game factor x fighter factor`
2. **The factor belongs to the game.** Strong and weak fighters of one game stay as far apart as they were.
3. **An opponent from another game counts as an average fighter of yours.** Some games give fighters attack and defence values. In Bloody Roar the average human hits at x0.74 and takes
   x1.33, which cancels out inside the game but not against Paul. So Alice does x1.18 to fighters of other games and takes x0.87 from them, on top of her own values. Bloody Roar against
   Bloody Roar stays as in the original.
4. **Time is the same.** All games so far run at 60 frames a second; frame data is copied.
5. **Own system, own cost.** Heat, Rage, Beast and Hyper stay as in their game. Nobody starts a round with something the original has to earn.
6. **The ends of a match are neutral.** Rounds, time, ring and wall strength come from the stage or the match.

If a comparison is far off: first check the combos, then the game's factor, then the fighter's. Never the frame data.

## Try your own numbers
1. Open `_shared/fairness/settings.json` in Notepad.
2. Change a number and save.
3. Rebuild: `.\pipeline run paul build` or `.\pipeline run alice build`.
4. `.\pipeline fairness check paul alice`

| Line | What it does |
|---|---|
| `game_factor` | `"auto"` = calculated. A number replaces it, for all fighters of that game |
| `fighter_factor` | extra factor for one fighter: 1.1 = 10% more damage |
| `balance_strength` | `false` switches rule 3 off |
| `factor_limits` | the smallest and largest factor `"auto"` may choose |
| `check` | the limits of the check below |

To go back, set `"auto"`, 1.0 and `true`. Every built project holds a `fairness.json` with version, factor and two marks: **custom** = built with your numbers, **provisional** = the
game's factor doesn't rest on real combos yet. The check says when a project was built with other settings than the current ones.

## Commands
- `.\pipeline fairness`: the factor of each game.
- `.\pipeline fairness check <a> <b>`: plays the combos in `characters/<name>/fairness_combos.json` on each other in the simulator, under a minute. Compares average normal combo, best combo with and
  without gauge, and carry. A combo that drops is reported and not counted.

## Real combos wanted
| Game | State |
|---|---|
| Tekken 8 | three combos of Paul (`games/tekken8/damage_rules.json`) |
| Bloody Roar Extreme | **waiting for combos from an Alice player.** Until then the factor compares only the two scaling rules with six equal hits: 0.887 |

When they arrive: inputs and number of hits into `characters/alice/fairness_combos.json` (`provisional` to false), original damage of each hit into `reference_combos` of
`games/bloody_roar_extreme/damage_rules.json` with `"form": "human"` or `"beast"`, `reference_is_measured` to true, rebuild, check.

First measurement, not to be tuned by yet: Paul's combo does 29 to Alice, Alice's best human combo so far 11 to Paul, as the rabbit 20. Her combos were found by trying.

## A new game
Copy a `games/<game>/damage_rules.json` and fill it in; the fields are explained at the top of `fairness.py`. Virtua Fighter 5 is an example.

## Three scalings compared
Six hits of 20 points each, in the original's own rules:
| | How a combo shrinks | Share of the bar | Factor |
|---|---|---|---|
| Tekken 8 | by number of hits in the air: 100, 70, 50, 40, 30, 30% ... | 34% of 190 | 1 |
| Bloody Roar Extreme | by damage so far: every hit does 100% minus the sum, at least 20% | 37% of 200 | 0.91 |
| Virtua Fighter 5 | by number of hits, softer: 100, 75, 75, 60, 48, 38% ... | 40% of 200 | 0.85 |

- Bloody Roar's scaling punishes **big** hits, Tekken's and Virtua Fighter's punish **many** hits. So no single curve is fair to all; a factor on top works for any curve.
- Virtua Fighter 5 is only an example. Its curve comes from a fan article that names no version, and its 200 health is not confirmed.

## Versions
| Version | Date | Change |
|---|---|---|
| 1.0 | 27 December 2026 | Named and versioned. Factors calculated at build time, settings file, stamp in each project, check. New: rule 3. Before: only the factor, typed into Alice's recipe (0.914) |
