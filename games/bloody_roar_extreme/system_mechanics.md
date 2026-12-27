# Bloody Roar Extreme: the game's rules, and how to build them

Written 27 December 2026, before the port of Alice. Goal (user): copy the original game's rules as closely as FightingEngine allows. None of it is Tekken's:
don't reuse Paul's Heat, bound, neutral guard or damage scaling.

**Where a rule comes from**
- **[code]** read in the program on the European Xbox disc (`default.xbe`; address given) or in a fighter's script. The numbers are the game's. My reading of
  the code is by hand and was not compared with the running game.
- **[guide]** the [spectator guide](https://sleepmodeau.neocities.org/posts/spectator-guide-brex), [Wikipedia](https://en.wikipedia.org/wiki/Bloody_Roar_Extreme)
  or [HardcoreGaming101](https://www.hardcoregaming101.net/bloody-roar-primal-fury-bloody-roar-extreme/); [search] only seen in a search summary.
- **[sim]** tried in FightingEngine's simulator on copies of FightMan. "Not tried" means the way is a plan.

The best source, the Mizuumi wiki (System, Glossary, FAQ, Alice), refuses automated reading. Pages saved by the user would settle most open points.

## 1. Health, damage, stun
| Rule | Numbers | Source |
|---|---|---|
| Health | 200 for all 17 fighters | [code] script, `bre_stats.py` |
| Damage of a hit | power x attack of the attacker's form x defence of the other's form; at least 1 | [code] 4bedf |
| Alice | human: attack x0.75, takes x1.35. Beast and Hyper: attack x1.00, takes x1.10. The others: `bre_stats.py` | [code] script |
| Two numbers per move | `power` in `moves.csv` is damage/stun, e.g. `13/15` | [code] 4bae0 |
| Combo scaling | hit 1 full. After that every hit does 100% minus the sum so far (power of the first hit plus the scaled stun of the next ones), never under 20%. Stun shrinks the same way | [code] 4be39 |
| Counter hit (hitting an attack), hit from behind | damage and stun x1.2 each | [code] 4b910; "from behind" likely |
| Opponent on the ground | x0.75, unless the move is made for it (OIUCHI) | [code] 4c019, exception likely |
| Hit stun | stun + 6 frames, at least 16 | [code] 4bfae |
| Blue health | 40% of the damage taken in any form can come back; a beast heals up to that limit. A guide says 30% | [code] 4f6b3 |
| Healing speed | Alice 2.8 health a second as beast or Hyper; not while being hit or down | [code] 4f53d |
| Turning human again | the blue health is lost | [code] 39206 |

For 100 health in FightingEngine: halve everything. Alice's jab (power 9) on a human Alice: 9 x 0.75 x 1.35 = 9.1 of 200, so 4.6 of 100.

## 2. Guard
| Rule | Numbers | Source |
|---|---|---|
| Light guard | stand still, or hold down against lows | [guide] |
| Heavy guard | hold G (down+G against lows); also back, by two sources | [guide] |
| Guard-break moves (flag BREAK, gold spark) | light guard: stagger, half damage, open to more. Heavy guard: blocked | [guide], [code] 4bdb8 |
| Block stun, light | half the stun + 5, between 10 and 24 frames, minus 2 | [code] 4c5bd |
| Block stun, heavy | stun + 9, between 13 and 120, minus 12; the 12 may be a separate first part, because heavy is said to last longer | [code] 4c556 |
| Chip damage | only from a beast or Hyper: 10% of the power. Can't knock out | [code] 4c534 |
| Dodge | tap G shortly before the hit (about 9 frames; the code takes a tap up to 13 frames old). Beats every level and guard breaks | [guide], [code] 392f0 |
| After a dodge | attacks from frame 8, free from frame 12; +360 gauge for a human | [code] 39ea3, 39e2d |
| Guard attacks (flag COUNTER, green spark) | the upper body guards like a light guard; lose to lows and guard breaks | [guide] |
| Guard cancel | G during the start-up of a special move stops it | [guide] |

## 3. Throws
| Rule | Source |
|---|---|
| 6G, standing against high, crouching against low; hits on frame 1, long miss | [guide] |
| Escape: any attack button in time. Command throws (236G): 6 + attack button; they can be ducked | [guide] |
| Length of the escape window: open | - |

## 4. Beast
| Rule | Numbers | Source |
|---|---|---|
| Gauge | one bar = 7680, two bars = 15359. Every match starts with one bar | [code] 4edd9 |
| Beast change | B with one bar or more, on the ground or in the air; can't be hit at the start | [code] 4ef80, [guide] |
| B with less | charges 480 | [code] 4f04b |
| Gain, human | 1 a frame; 30 x power when a hit lands; 20 x damage when taking one; 7.5 x power when blocking | [code] 4f400, 4c3ae, 4c3d5, 4c62b |
| Gain grows | with the length of a combo (+12.5% a hit), and x3 below 20% health | [code] 4f286, 4f2dd |
| Loss, beast | 120 x damage when hit (a bar lasts 64 damage), 7.5 x power when blocking. No loss over time | [code] 4c3f0, 4c638 |
| Back to human | knocked down with an empty gauge, or after a Beast Drive. The gauge is empty then | [code] 3996e, [guide] |
| Beast form | own moves on B, more cancels, chip damage, healing, higher jump (Alice) | [guide] |
| Air cancel (beast) | jump out of a hit that puts or finds the opponent in the air | [guide] |
| Beast Drive | uses the whole gauge. Alice has two (moves 142 and 143); the file lists the motions 2626B and 2124B, short forms of the real stick motions | [guide], script |

## 5. Hyper Beast
| Rule | Numbers | Source |
|---|---|---|
| Input | P+K+B+G, or a button of its own | [code] 38cfa, [guide] |
| Cost | free with two bars. Otherwise 30 health plus up to 50 for the missing gauge (one bar: 55 of 200); it can't knock you out. 40% of it is blue | [code] 4f060 |
| Duration | gauge jumps to two bars and drains 21 a frame: 12.2 seconds. Hits don't shorten it. Then human | [code] 4f4c8 |
| Also while being hit | works as an escape from combos | [guide], [code] 3b586 |
| Clock | stops while it lasts | [guide] |
| Alice's two abilities | kicks do x1.75 damage; stun doubled against an opponent in the air | [code] script 0x402000, 4bc4a, 4bc30 |

## 6. Movement, falling, stage
| Rule | Source |
|---|---|
| Sidestep on own buttons in Primal Fury; how in Extreme: open | [search] |
| Air recovery in four directions after a short stun; not from spins, big blow-backs or ground bounces; can be hit | [guide] |
| Quick recovery from a stagger, "rising attacks" from the ground, down attacks | [code] training menu texts |
| Walls break; through the gap there is a ring out. A setting decides if only the final round, or only a finishing blow, breaks them | [code] menu texts, [search] |
| Time 20, 40, 60, 90 or endless | [code] |
| Health and gauge at the start of round 2: a guide says they carry over. The code has a store for damage; when it is used is open | [guide], [code] 4ee17 |

## 7. How to build it in FightingEngine
| Rule | Way | State |
|---|---|---|
| Second model, staying transformed | `forms`, gauge, event on `idle` | works [sim] |
| Guard button | state with `holds_guard`, G held | works [sim] |
| Light and heavy guard, guard breaks | light: `holds_guard` on the standing states. Heavy: gauge `heavy`, refreshed by the G state. Guard-break move: event on the hit frame, `guarded` and `opponent.gauge.heavy <= 0` -> `TargetState` stagger, `opponent_health_add` | works [sim]; the event must cover only the contact frame |
| Beast gauge, gains, losses | gauge `beast_gauge` 0-15359 with events per move, as Paul's Heat. Gain x3 below 20% health: test on `health` | not tried; same parts as Heat |
| Blue health, healing | function `recoverable` as in `tekken_heat.py`, with 40% and per-frame healing in beast states | not tried; same parts |
| Attack and defence per form | `AttackMulSet`, `DefenceMulSet` while in a form's states | not tried |
| Combo scaling by damage so far | a variable for the sum, and a multiplier from it on each move | not tried. The engine's own combo limits count hits, not damage |
| Chip only as beast, never fatal | event as in `tekken_heat.py` | parts work for Paul |
| Dodge | state with `body_marks` invincible, entered by tapping G; attacks from frame 8 | not tried. Difficulty: G also starts the heavy guard |
| Beast change can't be hit | `body_marks` invincible | not tried |
| Hyper Beast during hit stun | hit stun is lent by the attacker and takes no input (`KNOWLEDGE.md`); needs a reader like the throw break | not tried, the hardest one |
| Kicks x1.75, stun x2 in the air | set per move while the Hyper gauge runs | not tried |
| Clock stops in Hyper | no setting found | may have to be left out |
| Breakable walls | the engine names wall durability; undocumented | not tried |
| Air cancel | route to a jump, `landed` and opponent in the air, beast states only | not tried |

## 8. Order for Alice
1. First slice in human form: idle, walk, jab, launcher, damage and stun by the formulas above.
2. Light and heavy guard, guard breaks, throws.
3. Beast form with gauge, healing and chip damage. 4. Combo scaling, counter hits, dodge. 5. Beast Drives, air cancel. 6. Hyper Beast. 7. Walls.

## 9. Open
Throw-escape window; sidestep; launch heights and pushback; round 2 carry-over; heavy block stun; which frame counts as the first; cancel points of each move.
Wanted from the user: the four Mizuumi pages saved from a browser, or a 60 fps recording of training mode.
