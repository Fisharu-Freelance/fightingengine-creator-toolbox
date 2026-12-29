# Fisharu Fairness System 1.2

Lets fighters from different games meet on equal terms. Every fighter keeps its own game's combo rules; the system sets how big the damage is and a few
defaults for what the games leave open.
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
7. **Two wall splats per combo** (the user's choice, 28 December 2026). A combo may throw the opponent against a wall twice, so "resplat" routes work. This is a default: a game with
   a rule of its own keeps it, and so does a game this would hamper. Then `games/<game>/damage_rules.json` gets
   `"wall_splats": {"per_combo": 1, "why": "..."}`. Tekken 8 and Bloody Roar Extreme use the default; Bloody Roar's data shows no limit of its own.
8. **Everybody has an anti-air against jump-ins from the front** (the user's choice, 28 December 2026; built for Paul and Alice). **The game's own anti-airs come first:** a fighter who
   has some uses those (Terry: Rising Tackle, d+HP). Only where the game has none, as in Tekken, comes the **generic anti-air**, until the character's creator designates a move. It can't be left out as a trait. It does not always hit cross-ups, where the jumper lands behind the defender; an answer to those is
   optional (rule 9).
9. **Anti-airs that also stop cross-ups are special** (the user's choice, 28 December 2026; the switch `cross_up` is built, no move has it yet). They are given out one by one, as balance or character variety asks for it, never by
   default. A character without a good candidate has none: that is a character trait, and one can be added later (the user, 28 December 2026). Suggested: a move that swings in an arc over the defender's own head, ideally one that already has high crush or armor in its original game.

10. **Cost and difficulty are rewarded** (the user's choice, 28 December 2026). A combo or sequence that spends a resource (Heat, Rage, beast gauge,
   Hyper, meter, own health) or is technically demanding (tight timing, just frames, hard motions, long routes) is expected to give more than a plain one: more damage, more carry
   distance, or a better setup against the opponent getting up (oki). One of the three is enough. So:
   - compare like with like: plain combos with plain ones, costly or hard ones with each other;
   - a hard or costly combo that beats a plain one is no reason to lower a factor. One that gives nothing extra is worth a look;
   - the original's own reward comes first. Add one only where the original has none or it got lost in the port;
   - the upper limits under `check` still hold: best plain combo 50% of the health, best with gauge about 75% (user, 28 December 2026), both without wall combos, which may do more; carry 6 metres: combos must not easily end in a ring-out from the start position.
   In the check: `"hard"` in `fairness_combos.json` holds the demanding combos (for example with a dash inside), `"gauge"` the costly ones. Each is compared with the fighter's own best plain combo:
   damage, way, time the opponent stays down. "LOOK" means it is better in none of them; that is a hint, not a failure.
11. **Characters may lack tools** (the user's choice, 28 December 2026). A gap, for example no answer to cross-ups or a weak answer to jump-ins, is welcome when it brings out the character's strengths and
   flaws and sets them apart from others. Write it down as a trait in `characters/<name>/README.md`, so nobody "repairs" it by accident. It can be filled later. The one tool nobody goes without: rule 8.
12. **Matchups needn't be 50/50** (the user's choice, 28 December 2026). Between two players of completely equal skill, up to **58 to 42** is acceptable. The check can't measure this, it only
   compares damage and distance; judge it from real matches. Rough guide: 100 matches between equal players still swing by about 10 wins either way, so don't change a fighter after a short set.

How rules 8 and 9 work in detail: [_shared/anti_air.md](../anti_air.md).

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
| `wall_splats` | wall splats per combo for every game without its own rule, 0 to 5 |
| `check` | the limits of the check below |

To go back, set `"auto"`, 1.0 and `true`. Every built project holds a `fairness.json` with version, factor and two marks: **custom** = built with your numbers, **provisional** = the
game's factor doesn't rest on real combos yet. The check says when a project was built with other settings than the current ones.

## Commands
- `.\pipeline fairness`: the factor of each game.
- `.\pipeline fairness check <a> <b>`: plays the combos in `characters/<name>/fairness_combos.json` on each other in the simulator, under a minute. Compares average normal combo, best combo with and
  without gauge, and carry. A combo that drops is reported and not counted.

## Real combos
| Game | State |
|---|---|
| Tekken 8 | three combos of Paul (`games/tekken8/damage_rules.json`) |
| Bloody Roar Extreme | ten strings with damage from an Alice player (`games/bloody_roar_extreme/damage_rules.json`) |

A list with the total damage of each combo is enough (`"total"`). The factor compares **the strongest three**, because Paul's three are strong ones too: short pokes against full combos would say nothing.
Bloody Roar fighters change form in every match, so it is three as a human and three as a beast: 28% of the bar on average, Paul 27%. **Factor 0.997.** Without the human string that ends by transforming
it would be 1.04. Hyper Beast (up to 45%) is left out, as Heat is for Paul.

**The check still fails, and the factor is not the reason:** Paul's damage comes from combos, Alice's from **traps** (terms in `_shared/terms.md`). Measured on 28 December 2026, Alice against Alice:
- Most of the player's strings are frame traps, also after a hit: the victim is free for 1 to 7 frames, fewer than the 9 of the fastest jab. Pressing jab in P,K,P,2K or 3P,P,P,2K gets hit by the next one; guarding works, but the last kick is low and beats a standing guard.
- 2P,2K,2K leaves 2 and 9 to 11 frames: only a crouching guard stops the last kick. 3K,K,4K leaves 2: a standing guard blocks the 4K. 4P,K is the only true combo of the list.
- K, P,K and 4P,K stopped on block are spacing traps against a jab: 1.5 to 1.6 m away it misses. Longer attacks were not tried.
- It follows from the original's stun (stun + 6 frames, checked against the wiki). The player's totals, always 0.84 x the plain sum, are then the damage when the opponent gets caught by every hit.

So don't raise her damage and don't close the gaps. Traps stand under `"frame_traps"` in `fairness_combos.json` and are not compared. Open: how often a trap catches somebody decides her real strength, and only matches between people show that.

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
| 1.4 | 28 December 2026 | Rule 8 made clearer: everybody has an anti-air from the front, only the one against cross-ups is optional. Rule 10 measured by the check (group `hard`). New: rule 11, characters may lack tools; rule 12, matchups up to 58 to 42 |
| 1.3 | 28 December 2026 | New: rules 8 and 9, a generic anti-air and cross-up anti-airs given out one by one. Rule 10: cost and difficulty are rewarded. Limit for the best combo with gauge 70 -> 75% |
| 1.2 | 28 December 2026 | New: rule 7, two wall splats per combo as a default that a game can replace |
| 1.1 | 27 December 2026 | Bloody Roar factor from real combos: 0.887 -> 0.997. Combos can be given as a total |
| 1.0 | 27 December 2026 | Named and versioned. Factors calculated at build time, settings file, stamp in each project, check. New: rule 3. Before: only the factor, typed into Alice's recipe (0.914) |

## Table for QA 3 (29 December 2026, provisional)
Damage of 100. Combos of the four newer fighters come from our simulator tests, not from players; dropped ones are left out.

| Fighter | Best plain combo | Best with gauge | Jab hits on frame |
|---|---|---|---|
| Terry | 9 against Zaki; the guide's combo lands only on FightMan's size so far | - | 5 |
| Zaki | 10 (fan series) | 19 (rush super, against FightMan) | 10 |
| Powered Akira | 24 (rush 2) | 26 (super f+1) | 9 |
| Donald | 17 (1, 2, 3, 4) | 22 (dance) | 4 |

Paul against Alice: normal combos 26 to 9, hard ones 31 to 13: still too far apart; waits for the user (factor 0.997).
