# Bloody Roar Extreme: the game's rules, and how to build them

Written 27 December 2026, before the port of Alice. Goal (user): copy the original game's rules as closely as FightingEngine allows. None of it is Tekken's:
don't reuse Paul's Heat, bound, neutral guard or damage scaling.

**Where a rule comes from**
- **[code]** read in the program on the European Xbox disc (`default.xbe`; address given) or in a fighter's script. The numbers are the game's. My reading of
  the code is by hand and was not compared with the running game.
- **[guide]** the [spectator guide](https://sleepmodeau.neocities.org/posts/spectator-guide-brex), [Wikipedia](https://en.wikipedia.org/wiki/Bloody_Roar_Extreme)
  or [HardcoreGaming101](https://www.hardcoregaming101.net/bloody-roar-primal-fury-bloody-roar-extreme/); [search] only seen in a search summary.
- **[sim]** tried in FightingEngine's simulator on copies of FightMan. "Not tried" means the way is a plan.

- **[wiki]** the Mizuumi wiki's [System](https://mizuumi.wiki/w/Bloody_Roar_Extreme/System), [Glossary](https://mizuumi.wiki/w/Bloody_Roar_Extreme/Glossary) and
  [Alice](https://mizuumi.wiki/w/Bloody_Roar_Extreme/Alice) pages, saved by the user in `Reference Material/Bloody Roar Extreme/` (local only).

**Order of trust (user):** game data first, online sources for what it doesn't show and as a check.
**Checked against the wiki:** block stun, hit stun and counter-hit stun of its three Alice moves (66P, 8K, running B) come out right to the frame, and so do her
attack, defence, healing and weight. **Frames:** `moves.csv` counts from 1. Start-up in the wiki = first active frame minus 1. A move lasts clip length minus 1.

## 1. Health, damage, stun
| Rule | Numbers | Source |
|---|---|---|
| Health | 200 for all 17 fighters | [code] script, `bre_stats.py` |
| Damage of a hit | power x attack of the attacker's form x defence of the other's form; at least 1 | [code] 4bedf |
| Alice | human: attack x0.75, takes x1.35. Beast and Hyper: attack x1.00, takes x1.10. The others: `bre_stats.py` | [code] script |
| Two numbers per move | `power` in `moves.csv` is damage/stun, e.g. `13/15` | [code] 4bae0 |
| Combo scaling | hit 1 full. After that every hit does 100% minus the sum so far (power of the first hit plus the scaled stun of the next ones), never under 20%. Stun shrinks the same way | [code] 4be39 |
| Counter hit (the opponent's attack has not come out yet), hit from behind | damage and stun x1.195 each | [code] 4b910, [wiki] |
| Opponent on the ground | x0.75, unless the move is made for it (OIUCHI) | [code] 4c019, exception likely |
| Hit stun | stun + 6 frames, at least 16. Checked | [code] 4bfae, [wiki] |
| Blue health | 40% of the damage taken in any form can come back; a beast heals up to that limit | [code] 4f6b3, [wiki] |
| Healing speed | Alice 2.8 health a second as beast or Hyper; not while being hit or down | [code] 4f53d |
| Turning human again | the blue health is lost | [code] 39206 |
| Push on hit | first frame (stun x 96 + 2048) / 32768 x 500 / weight, in metres; then x0.8125 each frame. Alice's jab on Alice: about 0.36 m. On block probably the same | [code] 4beaa, 4c7c2 |
| Launch (UKI, FURI, DOWN) | the push value is an angle that sets height and distance; `launch_m` in `moves.csv`. Main launcher 162: 0.78 m up, 0.80 m back | [code] 4b3d0 |
| Weight | launch speed x 4800 / (4000 + weight). Alice 650, Ganesha 1100, Uriko 500 | [code], [wiki] |
| Juggles get lower | the launch angle shrinks by 1/64 with every hit of the combo | [code] 4b3ff |
| Fall | 0.0049 m a frame faster every frame | [code] 4b430 |

For 100 health in FightingEngine: halve everything. Alice's jab (power 9) on a human Alice: 9 x 0.75 x 1.35 = 9.1 of 200, so 4.6 of 100.

## 2. Guard
| Rule | Numbers | Source |
|---|---|---|
| Light guard | stand still, or hold down against lows | [wiki] |
| Heavy guard | hold G or back (against lows with down) | [wiki] |
| Guard-break moves (flag BREAK, gold spark) | light guard: stagger that can't be shortened, half damage. Heavy guard: blocked | [code] 4bdb8, [wiki] |
| Block stun, light | half the stun + 5, between 10 and 24 frames. Checked | [code] 4c5bd, [wiki] |
| Block stun, heavy | stun + 9, between 13 and 120 frames: about twice as long. Checked | [code] 4c556, [wiki] |
| Chip damage | only from a beast or Hyper: 10% of the power. Can't knock out | [code] 4c534 |
| Dodge | press G when the attack comes out within the next 10 frames and is less than 3.5 m away; a press counts for 13 frames. Beats every level, guard breaks and unblockables, not throws. Not while blocking, attacking or being hit; walking is fine | [code] 392f0, 501f0, [wiki] |
| After a dodge | attacks from frame 8, free from frame 12; +360 gauge for a human | [code] 39ea3, 39e2d |
| Guard attacks (one per fighter, 214P or 214K, green spark) | the upper body guards like a light guard; lose to lows, throws and guard breaks | [wiki] |
| Just Defend | 4 4 G right before the hit; what it gives: open | [wiki] |
| Guard cancel | G during the start-up of a special move stops it | [guide] |

## 3. Throws
| Rule | Source |
|---|---|
| 6G: one throw for standing, one for crouching opponents; from behind: no escape. Hits on frame 1, long miss. Alice also has an air throw, which combos | [wiki], [guide] |
| **Escape window: 10 frames** from the grab. **Only the first press counts**; a wrong one closes the window | [code] 6db1a, script `240c0400` |
| Escape from 6G throws: P, K, B or G with no direction | [code] 6dbad |
| Escape from command throws: the last direction of the throw's input plus a button (236G: 6) | [code] 6db60, [wiki] |
| Most command throws can be ducked. Throws of Beast Drives can't be escaped | [wiki] |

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
| Beast form | own moves on B, more cancels, chip damage, healing, higher jump, wall jump | [wiki] |
| Air cancel (beast) | jump out of the recovery of the hit that launched the opponent | [wiki] |
| Beast Drive | uses the whole gauge; more gauge means more damage, and as much blue health comes back at once. In Hyper it can be repeated, with less damage. Alice has two (moves 142 and 143); the file lists the motions 2626B and 2124B, short forms of the real stick motions | [guide], script |

## 5. Hyper Beast
| Rule | Numbers | Source |
|---|---|---|
| Input | P+K+B+G, or a button of its own | [code] 38cfa, [guide] |
| Cost | free with two bars. Otherwise 30 health plus up to 50 for the missing gauge (one bar: 55 of 200); it can't knock you out. 40% of it is blue | [code] 4f060 |
| Duration | gauge jumps to two bars and drains 21 a frame: 12.2 seconds. Hits don't shorten it. Then human | [code] 4f4c8 |
| Also while being hit, blocking or lying (Hyper Burst) | blasts the opponent away for a little damage, with a longer recovery. Not out of throws | [wiki], [code] 3b586 |
| Clock | stops while it lasts | [wiki] |
| Alice's two abilities | Power Legs: kicks do x1.75 damage, break light guards and hit like counter hits. Consecutive Hit: stun doubled against an opponent in the air | [code] script 0x402000, 4bc4a, 4bc30, [wiki] |

## 6. Movement, falling, stage
| Rule | Source |
|---|---|
| Sidestep exists. In the European Xbox version it works as in Primal Fury, which players call broken; how it is entered: open | [wiki] |
| Walk, dash (66, 44), run (hold), both can be stopped by a dash the other way; crouch walk; running jump; stop jump | [wiki] |
| Lying down: hold 2 2. Highs and mids miss, lows hurt more; one attack per button; ends by itself | [wiki] |
| Air recovery: any button after a launch, G with a direction chooses where. Resets the combo scaling. Then one block in the air is possible, which ends in a helpless fall. Not from spins | [wiki] |
| Quick recovery: rotate the stick to shorten a stagger, not a guard crush | [wiki] |
| On the ground: K = rising attack (can't be hit at the start, very open when blocked); a direction = roll. Getting up is safe until the first input | [wiki] |
| Down + P, K or B hits an opponent on the ground | [wiki] |
| Air attacks chain K, P, B; the same one at most twice | [wiki] |
| Facing away: own attacks, more damage taken; hold G to turn after a hit | [wiki] |
| Walls consist of segments. Hits into one break it, harder hits sooner; through the gap there is a ring out | [wiki], [code] menu texts |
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
| Throw escape | as Paul's throw break: 10 frames, first press counts | parts work for Paul |
| Push and launch | per move from `moves.csv` | not tried |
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
Sidestep input; Just Defend; whether health and gauge carry over into round 2; the second value of the push pair (few moves use it); wall durability; cancel points
of each move. Read from the program but not seen in the running game: push, launch height, scaling, gauge amounts.
