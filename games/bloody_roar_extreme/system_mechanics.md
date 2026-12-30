# Bloody Roar Extreme: the game's rules, and how to build them

Goal (user): copy the original game's rules as closely as FightingEngine allows. None of it is Tekken's:
don't reuse Paul's Heat, bound, neutral guard or damage scaling.

[Xbox sources](game.md) | [Extraction](EXTRACT.md) | [Damage settings](damage_rules.json) | [Reusable mechanics](../../_shared/mechanics_catalogue.md)

## Controls and notation

Use the [notation key](notation.md). Facing right, 2 is down, 3 down-forward and 6 forward.
Mirror horizontal directions when facing left. Read 236P as `2 3 6 P` in the move table.
A plus between buttons means together. Commas separate string inputs. P/K/B/G mean punch, kick, Beast and guard/throw.
Motion gaps and chord tolerance are unknown. Replay with increasing pauses and button offsets until recognition fails.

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
| Just Defend (dash guard) | G during a dash, usually 4 4 G right before the hit. For 4 frames every height is blocked at once, standing or crouching; then it is a normal heavy guard. Heavy block stun. No gauge bonus found: it earns what any block earns (7.5 x power) | [code] 3a3d0, action 60, 4bd1e, [wiki] |
| Guard cancel | see Cancels in section 6 | |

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
| Air cancel (beast; Uranus also as human) | press up after the hit has landed while the opponent is in the air | [code] 3ab63, [wiki] |
| Beast Drive | uses the whole gauge; more gauge means more damage, and as much blue health comes back at once. In Hyper it can be repeated, with less damage. Power x (0.7 + 0.2 for each bar), and x (0.5 + 0.1 for each bar) with a flag that is probably Hyper [code] 36c81. Alice has two (moves 282 and 287); the file lists the motions 2626B and 2124B, short forms of the real stick motions | [guide], script |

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
| Sidestep: two buttons of its own, into or out of the screen. 40 frames, 1.5 m for Alice; hold the button (or G + an attack button) to keep walking sideways. G ends it; a dodge is possible during it. Forward or back bends the path | [code] 3a2d0, 3a640, actions 30, 31 |
| **The broken sidestep:** attacks normally turn towards the opponent, 3 degrees a frame (flag AUTODIR, up to 60 degrees off). In the European version the sidestep sets ENEAUTO on itself for its 40 frames, and then no attacker turns at all. The same script holds the repaired version, used when the region number is 0: same animation, flag not set. This disc sets the region to 2. That 0 is Japan is our conclusion, it fits the wiki | [code] 51fa6, 52051, 7cad1, script test `04117000 64130000`, [wiki] |
| Cancels, extracted `moves.csv` column `cancel`. `command`: a command move can come out on the first frame after the active frames (corrected: not when it touches; no test for a hit found). `G`: G stops this special move before its first active frame, then 10 frames of waiting. Some Hyper forms cancel everything (ability 0x10) or everything but specials (0x800); Alice's doesn't. Fits the wiki: Ganesha has it on almost every move | [code] 3aae0, 36940 |
| Strings: the next button counts from the start of a move until `press_until`; the next move comes out at `next_starts`, always after the active frames. Both count from the end of the active frames, also on a miss, and stand still during the freeze on a hit | [code] 36df0, 36940, 3f5c0 |
| Walk, dash (66, 44), run (hold), both can be stopped by a dash the other way; crouch walk; running jump; stop jump | [wiki] |
| Lying down: hold 2 2. Highs and mids miss, lows hurt more; one attack per button; ends by itself | [wiki] |
| Air recovery: any button after a launch, G with a direction chooses where. Resets the combo scaling. Then one block in the air is possible, which ends in a helpless fall. Not from spins | [wiki] |
| Quick recovery: rotate the stick to shorten a stagger, not a guard crush | [wiki] |
| On the ground: K = rising attack (can't be hit at the start, very open when blocked); a direction = roll. Getting up is safe until the first input | [wiki] |
| Down + P, K or B hits an opponent on the ground | [wiki] |
| Air attacks chain K, P, B; the same one at most twice | [wiki] |
| Facing away: own attacks, more damage taken; hold G to turn after a hit | [wiki] |
| Walls consist of segments. Each has its own strength and counts wear. One kind of contact only weakens a segment (it stops one point short), the other breaks it once the wear reaches the strength. A crack shows from half. Through the gap there is a ring out. The strengths are in the stage files, which we haven't read | [code] 6ab60, [wiki] |
| Wall settings: only in the final round, normal, weak (one hit), none, unbreakable | [code] 6b770, menu texts |
| Time 20, 40, 60, 90 or endless | [code] timer locator unknown, verify against the option table and menu |
| Round 2 target by user decision is full health with Beast carryover. Native behavior unknown. A guide reportedly carries both over. | user, [guide] passage unknown. Compare both bars before and after a nonlethal timeout. See section 7 for the engine reset. |

## 7. How to build it in FightingEngine
| Rule | Way | State |
|---|---|---|
| Second model, staying transformed | `forms`, gauge, event on `idle` | works [sim] |
| Guard button | state with `holds_guard`, G held | works [sim] |
| Light and heavy guard, guard breaks | light: `holds_guard` on the standing states. Heavy: gauge `heavy`, refreshed by the G state. Guard-break move: event on the hit frame, `guarded` and `opponent.gauge.heavy <= 0` -> `TargetState` stagger, `opponent_health_add` | works [sim]; the event must cover only the contact frame |
| Beast gauge, gains, losses | gauge `beast_gauge` 0-15359 with events per move, as Paul's Heat. Gain x3 below 20% health: test on `health` | built |
| Blue health, healing | function `recoverable` as in `tekken_heat.py`, with 40% and per-frame healing in beast states | built |
| Attack and defence per form | `AttackMulSet`, `DefenceMulSet` while in a form's states | built |
| Combo scaling by damage so far | a variable for the sum, and a multiplier from it on each move | built (`br_sum` in `bre_system.py`) |
| Chip only as beast, never fatal | event as in `tekken_heat.py` | built |
| Throw escape | the shared rule: `_shared/throw_breaks.md` | built |
| Push and launch | per move from `moves.csv` | built |
| Dodge | state with `body_marks` invincible, entered by tapping G; attacks from frame 8 | built |
| Beast change can't be hit | `body_marks` invincible | built |
| Hyper Beast during hit stun | attacker reads buttons in selected lent states via `escapes()` | same-game route in section 8, mixed coverage below |
| Kicks x1.75, stun x2 in the air | set per move while the Hyper gauge runs | built (`air_hyper` route) |
| Clock stops in Hyper | no setting found | left out |
| Breakable walls | `arena.walls`, `arena.wall_durability` (one number per wall) and `wall_damage` on each move. The earlier example of 2 per damage conflicts with Alice's provisional 5. See section 9 for missing native evidence. The cracked look from half strength is not possible, a stage script can't see the wear | built, see section 8 |
| Air cancel | route to a jump, `landed` and opponent in the air, beast states only | built (`touch` gauge in `bre_system.py`) |
| Sidestep, repaired version | Alice's attacks get `turn.phases` `{"mode":"track","until_active":true,"rate":3,"budget":180,"cone":120,"lose_evading":false}`. In 24 timings 19 attacks still hit a sidestep; with `lose_evading` true, which is what the broken version does, 9 | works [sim], tried with Paul's moves. In FightingEngine the attacker's move decides this, so Paul's attacks follow Alice by Paul's rules |
| Sidestep input | two added buttons, as on the original pad; hold = sidewalk | built |
| Just Defend | from the back dash G goes to a 4-frame state with `reversals = [{"start":1,"end":4,"target":"<block state>","deflect":true,"levels":["high","mid","low"]}]`; the block state adds the gauge | works [sim]: highs, mids and lows blocked with G 3 frames before the hit, no damage; 8 frames before is too early |
| Command cancel, G cancel | `moves.csv` flags select `motions()` with execute set to `end` and no explicit contact check, or G through `start - 1` | built, transition boundaries unknown |
| Gauge carried into round 2 | not possible in 0.1.0: gauges and variables are reset. Instead every round starts with one bar, as the original match does | tested [sim] |

## 8. Built for Alice
All in `tools/bre_system.py`, which works for other fighters of this game too; checked in the simulator, not by hand.

| Rule | State |
|---|---|
| Movement, moves, strings, throws, reactions, launches, damage, stun, scaling, counter hits, hits from behind | built |
| Light and heavy guard, guard breaks, dodge, Just Defend | built |
| Beast form, gauge, blue health, healing, chip, both Beast Drives, air change, Hyper Beast | built |
| Hyper Burst | out of block stun, lying, flights, spins and hits on the ground |
| Walls | `wall_impact = auto`, wear = 5 x power x factors: the fourth crash of K,K,6K breaks a dojo wall |
| Air recovery, burst while hit | `escapes()` in `bre_system.py`: the flight or hit is a `custom_state` that reads the buttons and hands over to a role, `goto = self:recover` (24-receiver). Between two Bloody Roar fighters only: the attacker's gauge `rival` says so, because a fighter without the role would stand up in mid-air [sim] |
| One block in the air after it | G or back: `a_air_guard` catches with `reversals` (`deflect`), then a helpless fall, faster than normal [sim] |
| Spins | no air recovery out of 183, 272 and 279 (`SPINS`), only the Hyper Burst [sim] |
| Gauge into round 2, clock stop | not possible |
| Voices, intro, win line | built: calls from the script (`voices.csv`), intro = action 44, win = 42; pain and knockout sounds by length and position, not by listening |
| Guard attack 214P, 8B as a hit grab, stun x2 in the air during Hyper, wall jump as a beast (input and way are ours) | built |
| Breaking Tekken throws | Same keys for everybody: `_shared/throw_breaks.md` |
| Quick recovery from staggers | `quick_recovery()`: the lent state counts the changes of direction [sim] |
| Cracks in walls | not possible: a stage can't see the wear |
| High crush, low crush, airborne frames | built from the wiki's notes (`characters/alice/body_frames.csv`): the script of the game doesn't name them |
| 214K,K and K,K,4K break guard only as a beast | built: the script keeps two sets of flags, human and beast |

### Compared with a full frame data page (28 December 2026)
`tools/compare_wiki.py` compares `moves.csv` with a saved page: 47 of the moves agree in power, start-up, active frames, recovery and hit stun. It found two errors of ours: 5B and j.6B
had another move's data (`make_table.py` looked up shared scripts wrongly). j.6B really is active for 28 frames. What is left differs by counting: moves with several hits, landings
(8K), and air P, which the game starts on frame 5 and the page on 7: the game counts.

### Compared with a general reference written by ChatGPT (28 December 2026)
Folder `Bloody_Roar_Extreme_Markdown_Reference` (local only). It holds no damage or frame numbers and calls its combos practice templates. Most of its system pages follow the
[Spectator's Guide](https://knbyo.neocities.org/archive/spectator-guide-brex/), which was read too. Its rules agree with sections 2 to 6 except here:

| It says | We keep | Why |
|---|---|---|
| back = light guard | back = heavy guard | two Mizuumi pages say so; the guide only says "neutral" for light. Not found in the program yet |
| dodge window about 9 frames | attack within 10 frames, a press counts for 13 | [code] |
| throw escape with an attack button | no longer: `_shared/throw_breaks.md` | [code] |
| Beast Drives 236236B, 214214B | 2 6 2 6 B and 2 1 2 4 B, also P+K+B | the game's command list; the longer motions contain the short ones |
| no air recovery out of spins, heavy blowbacks and ground bounces | spins only | Mizuumi allows it after a knockback |
| special moves out of the start of a jump (from the guide) | built already | `movement_set_jump` takes all motions |

Alice's command moves, dash and run attacks in it are all in our table. Her 236G, 64P and air throw are missing there.

## 9. Wall durability gap

The original wall strength and the original wear-per-hit number are still **unknown**. The stage code identifies per-segment strength and wear, but the extracted stage files containing those values were not available in the repository worktree for this pass. The `wall_per_damage = 5` value used by `games/bloody_roar_extreme/tools/bre_system.py` is an engine default/invention, not a measured Bloody Roar value. The generic FightingEngine convention of 100 for a normal wall and 200 for a hard wall is also not evidence about Bloody Roar's stages.

The missing values must be read from the original stage files under the local, gitignored extracted data (`01_extract/raw/bloody_roar_extreme/stages`, including `stage_04.glb` and `stage_07`) or verified against the original game. Until then, do not label the current wear formula as faithful to the original. The current implementation remains a provisional approximation: `wall_break.per_damage` and `wall_damage` in `bre_system.py`.

## Move data and build mapping

From the repository root after [extraction](EXTRACT.md), run
`python games/bloody_roar_extreme/tools/make_table.py 01_extract/raw/bloody_roar_extreme/ali characters/alice`.
[The converter](tools/make_table.py) protects existing tables unless forced. Check these outputs under
`characters/alice/`. In [recipe.json](../../characters/alice/recipe.json), `sheet.system` selects
[bre_system.py](tools/bre_system.py) and `sheet.bre` holds fighter settings.

| Source | Builder input and check |
|---|---|
| [0000.seq decoding](tools/bre_moves.py), inputs and moves | `moves.csv` uses action id, input, form, clip, start/end, damage, stun, level, more_hits, push and launch. Check each hit by hand. Extracted cancel tokens become lowercase flags including command and g. |
| String lists | `strings.csv` expands start_actions into after, retains input and maps action to move. press_until and next_starts become until and starts directly. The decoder already adds window_a and max(window_b, 1) respectively to the last active frame. Count from move frame 1. Preserve the end marker for a negative first offset and blanks for unresolved origins. |
| Paired scripts and clips | `throws.csv` pairs action and clip_file with victim_action and victim_clip_file. Compare both lengths through release. |
| Script sound calls | `voices.csv` maps action/form/frame to voice. `effects.csv` maps action/frame to kind and number when effects are enabled. |

### Checks from the repository root

With a built Alice and working simulator, run `python games/bloody_roar_extreme/tools/check_moves.py characters/alice/recipe.json`
for input selection at distance. Append `--hit 0.9` for damage and reactions or `--beast` to repeat in Beast.
With a private Markdown frame table in the [comparison format](tools/compare_wiki.py), replace PAGE.md in
`python games/bloody_roar_extreme/tools/compare_wiki.py characters/alice/moves.csv PAGE.md`.
Expect differences, unmatched moves and notes. Compare page Su + 1 with start.

Proposed boundary tests below are unrun. Record native and editor traces separately.

- Cancel a flagged move on hit, block and miss. Try the last active frame and the next frame, separating freeze from move time. Section 6 predicts the latter for command cancels. Earliest observed transitions remain unknown in all three cases. Test G immediately before and at startup's first active frame.
- For a front 6G count the grab as frame 1. Section 3 predicts neutral P succeeds on 10 and fails on 11. Try forward+P first then neutral P inside the window. Expect failure after the wrong press. In the editor use the [shared rule](../../_shared/throw_breaks.md) instead. Test D or F alone versus both at 20 and 21 for normals, reversing the chord requirement for commands. Only pre-damage inputs within the window should work.
- Repeat Hyper Burst with a same-game and a mixed attacker. In [escapes()](tools/bre_system.py), listed standing hit-stun states and other grounded hit states allow Burst, as do flights and spins. Only flights also allow air recovery. The rival check excludes mixed pairs from this route. Other mixed routes, unlisted standing hits and hits on a prone fighter remain unknown. Test lying and block stun independently in each matchup since section 8 reports no matchup split for those cases.

## 10. Open

- Throw reach and invulnerability are unknown. Sweep distance for each throw and log immunity flags and the first throwable frame after recovery.
- Match rules remain open for round count, equal-life timeout, double KO, rematch and training overrides. Record settings and result screens for each case. Locate the timer table and carryover passage cited in section 6.
- Compare health and gauge deltas for the same string in human, Beast and Hyper forms, then log landing, recovery and turn frames. Repeat against a fresh wall and a worn segment to isolate stage wear.

- Resolve wall strength and wear as described in section 9. For the unknown second push value, compare displacement on moves with and without it at fixed spacing. Push, launch height, scaling, gauge amounts, turn rates and cancels still need native playback checks.
