# KOF: Maximum Impact: system mechanics

[Disc and formats](game.md) | [Extraction](EXTRACT.md) | [Implementation notes](knowledge.md) | [Damage settings](damage_rules.json)

## Controls and notation

[Buttons](game.md#the-game) are light/heavy punch (LP/HP), light/heavy kick (LK/HK), taunt and sidesteps L/R.
Read f/b relative to facing, d/u as down/up and df as down-forward. Spaces separate successive inputs
(`f f` repeats forward). A plus joins simultaneous inputs. See section 6 for movement and section 2 for guard.

**Sources.** Unless a line says otherwise, a number was read from the game's program or a fighter's files (disc SLUS-20923), with the tools in `tools/`.
Names in `code font` are the functions or tables: `kofmi_read.py GAME.iso NAME` shows them. Marks: **[computed]** = worked out from those numbers,
**[?]** = not certain. Nothing was checked in the running game yet.
60 frames = 1 second. Distances in cm. Frames count from 1. "Free" = can act again.

## 1. Health, damage, stun
| Rule | Value |
|---|---|
| Health | 200 |
| Story mode only: factors by difficulty | damage 0.8 to 1.6, health 0.9 to 1.2 |
| Combo scaling | 100, 90, 80, 70, then 50%. The step moves on when a hit comes from another attack than the hit before (`player_get_dmg_revise`). In a move with several hits the first hit uses the present step, the others the next one |
| Rounding | the health left loses its fraction, so every hit is rounded **up** (`player_set_damage`). Reported comparison with a guide (title and passage unknown, recover the cited combo lists before using as independent evidence): Terry's 11 hits = 62, Maxima's 4 hits = 39 |
| Counter hit | damage x1.5, only while the victim is in a `counter` window of a move. Terry has them on specials and supers, not on normals |
| Chip damage | own value per move: normals 0, Terry's specials 2 to 4 per hit, Buster Wolf 6. Chip does not KO |
| Hit stop | 4 frames (`HITSTOP_COUNT`) |
| Hit slow motion | Requires attack byte 9 >= 2 and KO task inactive. No qualifying Terry records. See T3 below |
| Juggle limit | none found. Scaling and reset (below) do that job |

### T3. Terry and hit slow motion

**No Terry move qualifies from its stored data.** On the US PS2 disc, part 0 of `03teatk0.pak` has 180 records of 16 bytes each.
Every byte at offset 9 is 1. This covers all 71 scripted hit spans (68 distinct attack indices) and all seven
[shot and explosion entries](../../characters/terry/shots.csv) (indices 78, 79, 124, 129–131 and 137).
Leave extra slowdown off for these hits, including counters and supers. Keep the separate four-frame hit stop.
This is a static result. A runtime replacement or edit of the record could change it. To check a reported exception,
break at `0x37ad98` on contact and log the move, hit number, byte at `a1+9` and `gKOTaskEnable`.

**Trigger and timing in SLUS_209.23.** Both body and effect collisions call `player_hit_slow`
(`PClsnHitWork_Parts2Parts` at 0x3745b8 and 0x374c4c, `PClsnHitWork_Efct2Parts` at 0x37447c).
At 0x37ad90 the routine returns if unsigned byte 9 is below 2 or the KO task is enabled.
Otherwise it starts or resets a shared task for both players. For byte value N, `HitSlowTaskInit` or
`HitSlowChgSpeed` sets speed to 25% and the countdown to N. `HitSlowTaskWork` decrements it for N updates,
uses the next update to switch phases, then sets speed to `0.25 + 0.75 * i / 16` for i = 1 through 16.
KO interrupts the task. The 16 updates describe only recovery. Total displayed frames and overlap with hit stop
have not been measured. Do not add a fixed 16-frame delay.

**Sources checked 2026-12-30.** [GameFAQs release details](https://gamefaqs.gamespot.com/ps2/919020-king-of-fighters-maximum-impact/data)
identifies SLUS-20923. The timing and conditions come from the local disc executable
(SHA-256 `b789dd9140431ac52d838ee111ee752e4b99eff45138031ed868f3777954971e`).
To reproduce from this game's `tools/` directory, substitute the disc path for GAME.iso.
The [disassembler](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/f0ed97d6696d317ebc01ea326985118d092899fe/games/kof_maximum_impact/tools/kofmi_code.py)
shows the branches and the [move reader](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/f0ed97d6696d317ebc01ea326985118d092899fe/games/kof_maximum_impact/tools/kofmi_moves.py) reads the attack table.

```text
python kofmi_code.py GAME.iso code PClsnHitWork_Parts2Parts PClsnHitWork_Efct2Parts player_hit_slow HitSlowTaskInit HitSlowChgSpeed HitSlowTaskWork
python -c "from kofmi_moves import *; import sys; d=sys.argv[1]; f=Fighter(Archive(Disc(d)),Program(d),'te'); assert f.atk[9::16]==bytes([1])*180; r=list(f.rows()); print(len(r),len(set(x['attack_index'] for x in r)))" GAME.iso
```

**Stun after a hit on the ground: frame from which the victim is free**
| Strength | Standing | Crouching |
|---|---|---|
| Light | 14 | 16 |
| Medium | 16 | 18 |
| Heavy | 20 | 22 |
| Stagger | 26 to 27, walks back 73 to 119 | 37 |
| Trip / sweep | 44 / 58 (sweep: invincible 50 to 58) | same |
| Crumple | falls, then lies | same |

- Example: LP leaves the attacker about +3, d+LK about +1 **[computed]**.
- Hits from behind use their own list of reactions.
- Pushback is a value per attack (cm, at most 100). It starts fast and slows down over the stun: `1 - (1 - t)^5`. Only victims who stand, crouch or lie are pushed; sweeps and launches are not.
- **Flights** (`player_dmg_*_work`: gravity, forward, up, drag; height = up x t - 1.5 x gravity x t^2, cm and frames): normal launch 0.25/12/13, spinning 0.25/22/12, straight down 1.0/10/0, upward (Rising Tackle) 0.35/5/20, far (blow-back) 0.13/35/4, hit in the air 0.35/10 or 13/12.
- **Reaction 43 carries the victim** 5 cm up per frame with the attacker until the last hit (Rising Tackle HP).
- **Hit model:** 16 balls and tubes in part 2 of the costume's pak. Terry: hand 15.5 cm, forearm 12.4, foot 22.6, shin 17.4, thigh 18.6, head 20.
- The travel of a chained attack counts from the first attack of the chain (`kofmi_chain.py`).
- **Hit in the air by a light to heavy attack: reset.** The victim falls for 42 to 45 frames and is invincible from frame 11 or 17.
- **Hit in the air by a launching attack: can be juggled.** Those falls have no invincible frames.
- A lying fighter can be hit (29 frames of reaction).

## 2. Guard
| Rule | Value |
|---|---|
| Input | hold back; down-back crouches |
| When it starts | only while the opponent attacks within 300, or a projectile is within 300. Otherwise back walks backward |
| Levels | `any`: standing and crouching guard. `overhead`: standing only. `low`: crouching only. `unblockable` |
| Overheads | all jump attacks, and a few moves on the ground |
| Guard stun, standing | 8 light, 10 medium, 12 heavy, 16 other, then 7, 9, 11 or 15 frames to lower the guard |
| Guard stun, crouching | 10, 12, 14, 18 |
| Can lowering the guard be cancelled? | **[?]** |
| In the air | no guard found |
| Cross-up | the game looks at the posture, not at the side. **Whoever is guarding already keeps blocking an attack that passes over them** |

**Guard gauge:** 15 points. A blocked attack takes 1 (all of Terry's except Buster Wolf: 0). At 0 the guard breaks: 33 frames (animation 360), thrown back 60. The gauge is full again after 300 frames. It belongs to the defender.

The exact disc records for 15, 33 and 300 are unknown here. Trace gauge initialization, `player_gbreak`
and the refill counter in SLUS_209.23. [The builder](tools/kofmi_system.py) counts from the last block.
The native refill origin is unknown. Repeat a block partway through refill to distinguish reset from continued counting.

**Waves and geysers** (`Effect03te....`, numbers from the scripts and `shapes.csv`): Power Wave starts 110 cm ahead, 16 cm a frame for 50 frames, a ball of 30 cm at 50 cm height; only one at a time (`terry_run_chk_sp00L`; `_run_chk_` = "may it be done"). Round Wave: a dome 110 cm ahead, 12 frames, low. Geyser: a column that grows to 2.85 m in 12 frames; the Triple Geyser's stand 1.1, 2.6 and 4.1 m ahead. Buster Wolf: if it hits and is not blocked, the explosion follows by itself (animation 315, 60 damage).

**Out of a run** every standing attack, throw and special is possible (`player_button_act_tbl`); letting the stick go stops at once.

**Guard cancels:** during guard stun only, 1 stock each.
| Input | Does |
|---|---|
| HP+HK | counterattack (animation 264), 5 damage, no meter gain. Every fighter has one, start-up 8 to 23. Terry: frame 20, invincible 1 to 41 |
| LP+LK with forward or back | roll |

## 3. Throws
| Rule | Value |
|---|---|
| Input | forward or back + HP (reach 80) or + HK (reach 70) |
| Damage | 20 (Terry) |
| Out of reach | no miss animation: the distance is asked first, the buttons give the normal attack |
| Does not work on | opponents who guard, are in stun, in the air or lying |
| Protection | 5 frames after recovery or guard, 16 after certain moves |
| Break | **press the same button as the thrower.** Window for Terry's: 16 frames (HP throw), 10 frames (HK throw). **In our build:** one rule for all, `_shared/throw_breaks.md` |
| Command throws | checked at 140; some fighters' can be broken with other buttons, most have no break |

## 4. Meters
- Power: 3 stocks of 100. Attacker gets the value in the move table (Terry: 10 per hit, 0 for the counterattack). The victim gets half of the damage. A special gives 5 when used.
- The first hit of a round gives its side 1 stock.
- Super moves cost 1, 2 or 3 stocks. Terry: Power Geyser 1, Triple Geyser 2, Buster Wolf 3.
- Also paid with stocks: guard cancels.
- No other meter found (no health-based power-up).

## 5. Attacks: chains and cancels
- **Chains ("stylish moves"):** each normal lists its next attacks: button, time window, new animation. All of Terry's need contact (hit or block). His 41 steps: `moves/chains.csv`.
  The game's list also has conditions such as "opponent in the air"; Terry uses none.
- **Normals into specials and supers:** only in the windows of the column `cancel`, mostly "after contact". Basic LP, HP, LK, HK, d+LP, d+LK and d+HK have none: they only chain.
- **Command moves** (f+HP, df+LP and so on) can also be cancelled during their first frames, without contact.
- Free cancel of specials into supers: none in Terry's data.
- A special input has a priority number: 20 supers, 10 and 11 specials, 1 command moves.
- **Aim:** an attack turns to the opponent once, at its start. It does not follow after that.
- **Hit test:** 16 body parts. Each attack names its hitting parts. An invincible part, or a part that blocks by itself ("guard point"), is set per frame.

## 6. Movement
### On the ground
| Movement | Input | Frames | Travel | Invincible | Free from |
|---|---|---|---|---|---|
| Walk | forward / back | - | 5 / 4 per frame | - | always |
| Run | f f | - | 10 per frame | - | always |
| Backstep | b b | 33 | -190 | none | 27 |
| **Sidestep into the background** | LP+LK, or L | 30 | 107 sideways | **1 to 10**; arms and left leg also 12 to 24 | 26 |
| **Sidestep to the viewer** | down + LP+LK, or R | 30 | 96 sideways | **1 to 10** | 26 |
| Sidewalk | hold the sidestep | loop of 54 | 2.5 per frame, 10 degrees off the pure side direction | none | into normals or a jump at once |
| Forward roll | forward + LP+LK | 30 | +246 | 1 to 17 | 28 |
| Back roll | back + LP+LK | 35 | -238 | 1 to 19 | 33 |

- A sidestep can be cancelled into a special or super in its first 5 frames.
- **What beats a sidestep:** an attack that is still active after frame 10, and throws after the invincible frames **[computed]**. There is no "homing" flag.
- **Turning:** standing and crouching fighters turn to the opponent, at most 10 degrees per frame. More than 80 degrees: a turn of 25 frames. Nobody turns during an attack or in the air.
- Fighters stay within 1000 of each other. Bodies push each other on the ground. A jumper passes over a grounded fighter, so cross-ups exist.

### Jumps
Height at frame t: `up x t - 1.5 x 0.35 x t^2`. Distance = forward speed x frames; backward x0.75.
| Jump | Input | Speed forward / up | Height | Frames in the air | Distance |
|---|---|---|---|---|---|
| Hop | tap up (released within 4 frames) | 5 / 15 | 107 | 29 | 143 |
| Normal | hold up | 5.5 / 18 | 154 | 34 | 188 |
| Long hop | after d or a run, tap up | 9 / 15 | 107 | 29 | 257 |
| Super jump | after d or a run, hold up | 10 / 18 | 154 | 34 | 343 |

Height, frames and distance **[computed]**. The direction is fixed at take-off, along the line to the opponent. No steering, no guard and no turning in the air.

### Falling and getting up
| Action | Input | Frames | Travel |
|---|---|---|---|
| Quick recovery | LP+LK in the first 2 frames on the ground | 32 to 43 | forward 284 to 340, back 218 |
| Get up | wait or press up | 12 | 0 |
| Roll sideways | direction + button while lying | 38 to 40 | 118 to 146 |

No invincible frames are written in these animations. Whether the lying posture protects: **[?]**.

### Stage and walls
- Stages end in walls: a circle (radius 1195, one stage 595) or a rectangle (about 450 to 1025 from the middle). **No ring-out found.**
- Hit into a wall on the ground, within 0.2 s of the hit: **wall stagger**, 26 frames, free from 20, pushed 115 to 131 off the wall. At most 5 per combo.
- Hit into a wall in the air: **wall bounce**. At most about 6 wall reactions **[?]**.
- Only attacks with a flag in their record cause wall reactions.

### Rounds
- Health is full again each round; survival modes give some back by the time left (`LIFE_HEAL`).
- Rounds and time are options (`GameOptionDefault` = `0 3 1 1 0 1 0`). Byte 0 is the difficulty. Which byte is what else, and the length of a second on the clock: **[?]**.
- The taunt has its own button.

### Mission and practice mode
- 40 missions (`MissionSetWorkTbl`, 64 bytes each: fighters, time, one goal with a number, handicaps). The goals are counts, for example hits or guards (`MissionSetPlayingCheck`). **No mission stores a button sequence.**
- Practice mode has only a menu and settings (`PracticeGame...`, `pause_practice_menu`). No combo trials, tutorials or starter combos were found by name. The Xbox version was not checked.

## 7. Anti-airs, over all 20 fighters
All windows: `<fighter>_moves.csv` and `antiair.csv` from `kofmi_moves.py GAME.iso OUT all`.
| Kind | Data | Examples |
|---|---|---|
| Rising special | first hits on frame 3 to 8 (depends on the fighter), 14 to 20 damage, **whole body invincible from frame 1 to about the first active frame**, launches, 42 to 73 frames long | Terry's Rising Tackle, Ryo 1 to 6 or 8, Rock 1 to 14, Yuri 1 to 8, K' 1 to 9 |
| Only the upper body invincible | from the start to about the first active frame | Kyo, Mai, Leona, Lien |
| Guard point on hip, belly, chest | first 10 to 17 frames | Kyo, Ryo, Ralf, Duke, Seth |
| Normal: d+HP | hits on frame 4 to 12 (Duke 19), 13 to 20 damage, usually no protection. The jumper is reset, no combo | nearly everyone |

- The jumper has no guard, so a hit that reaches always counts.
- **No rule for cross-ups:** the rising move aims once at its start and goes up almost straight. The jumper wins if they are behind by then.
- The price is the recovery: a missed rising special leaves the fighter open for 40 frames and more.

## 8. How it is built in FightingEngine
Built = in `tools/kofmi_system.py` and played in the simulator with Terry.
| Mechanic | Way | State |
|---|---|---|
| Damage, chip, stun, pushback, launches | table values; flight speeds on the attack's `reaction_routes` | built |
| Level `any` (blocked standing and crouching) | low twin of the attack against a crouching opponent: `both_heights()` in `tekken_defence.py`; waves: two shots that share the postures | built |
| Guard | FightMan's; the dummy and Terry hold back | built |
| Guard gauge and break | gauge `guard`, own event with `goto` | built |
| Guard cancels | own event, condition `guarding`, one stock | built |
| Normal throws with [shared breaks](../../_shared/throw_breaks.md) | `sheet.kof.throws`, see below | built |
| Three stocks, power for damage taken, first hit of a round | gauge `power` 300, gauge `opening` | built |
| Chains and cancels after contact | routes with `contact.` conditions; early buttons are remembered | built |
| Waves, geysers | `[Projectile]` blocks from the recipe's `shots` | built |
| Sidestep, rolls, run, hop, jump, super jump | own clips and speeds | built |
| Air reset or juggle, quick recovery | own reactions, FightMan's get-up | built |
| Invincible parts | whole body, and single limbs (`hurt_windows`: the body without them) | built |
| Sidewalk (loops 15 and 16), wall bounce | hold LP+LK, L or R; engine's own wall reaction | built, works in the simulator (29 December) |
| Wall stagger on the ground | reaction route `near_wall`, motion 184 (26 frames, 1.24 m forward), free from 20, first 5 hits of a combo; "near" is the engine's 0.65 m instead of 0.2 s | built, works in the simulator (29 December) |
| Hit slow motion | Off for Terry | T3 above. All stored values fall below the trigger. Live check pending |
| Guard already held stays valid on a cross-up; guard only while the opponent attacks | - | not tried |
| Counter hit only in windows | he himself takes 1.5 times the damage in the window (variable `window`), whoever hits him | built, 6 becomes 9 |

### Move data and build mapping

From `games/kof_maximum_impact/tools/`, substitute the owned disc path for GAME.iso and a private output directory for OUTPUT_FOLDER.

1. Run `python kofmi_extract.py GAME.iso OUTPUT_FOLDER te` for Terry. Check `SUMMARY.txt` for failed steps even if later steps ran. Verify `clips/` and `moves/` before using them.
2. Check [Terry's recipe](../../characters/terry/recipe.json). Set `sheet.system` to `games/kof_maximum_impact/tools/kofmi_system.py`. Under `sheet.kof`, check prefix, supers, guard_cancel, throws and shots against this fighter.
3. Preserve hand edits first. `python kofmi_table.py GAME.iso OUTPUT_FOLDER/moves ../../../characters/terry` **overwrites** the generated tables. [Conversion](tools/kofmi_table.py) writes one hit per `attacks.csv` row (anim, start/end, damage, level, reaction, counter_window), `chains.csv` (anim, then, first/last, to, after_contact) and `reactions.csv` (reaction to posture-specific animation, frames and free frame). Only a nonempty shots list generates `shots.csv`. Match its anim, frame and attack_rows.csv row to each recipe entry in order. The builder pairs by position, so check counts too.

The [catalogue](../../_shared/mechanics_catalogue.md) covers damage settings and body protection. Use section 8 for this game's routes and gauges. Its 29 December wall results supersede the builder header's 28 December missing-feature list for simulator coverage only.

### Proposed editor tests (unrun)

| Setup | Expected comparison |
|---|---|
| Throw from the front with f+HP, then f+HK. Count from hold frame 1. | Native section 3 predicts matching HP at 16/17 and HK at 10/11 succeed/fail respectively. Swap buttons for failures. Both recipe breaks are 20. The builder uses [BREAK](../../05_generate/tools/throws.py) with the normal selector. Either D or F alone should break without damage, D+F or kick alone should fail. Expect success on 20 and failure on 21 if damage has yet to land. Probe either side of damage onset too. Damage can cut the window short. Record the effective last frame separately for each throw. |
| Hit Terry with the same unscaled six-damage strike during his counter window and just outside it. | Expect 9 then 6 with identical health, posture and modifiers. Compare launch, stun and displacement with the selected reaction row. |
| Block an any-level hit standing and crouching, then repeat to depletion. Try a guard cancel with and without stock. | Both postures block. Compare chip and break duration with sections 1-2. Only the funded cancel spends a stock. |
| Start a fresh round, land the first hit, repeat it and try each super just below and at cost. | Check the one-time bonus and section 4 deltas. Compare projectile hit frames and damage with the paired shot row. |
| Press a chain button at last and last+1 on hit, block and miss. | Check target and contact requirement against the chain row. Repeat a limb-only strike inside and outside the listed invincibility frames. |
| Replay section 6 inputs on both sides of the hop threshold, then sidestep, roll and run. Launch near and away from a wall. | Compare clip, travel and first free frame with section 6. Check ground stagger against section 8, then compare air reset, juggle and quick recovery with the posture row. |

## 9. Order of work and open points

| Unknown | Evidence needed before configuring it |
|---|---|
| Double tap, chord tolerance and early buffer | Vary tap spacing, button skew and lead before recovery one frame at a time. Record last acceptance and first rejection in both facings. |
| Starting power, whole-stock carry and fractional reset | Record both gauges before the first hit and across a round ending with whole and partial stock. |
| Round options and clock | Change one menu option per dump of GameOptionDefault and time several displayed ticks at each setting. |
| Timeout scoring, ties, double KO and rematch | Record unequal and equal life at expiry, simultaneous lethal hits and the subsequent result, selection and reset screens. |
| Juggle limit and remaining [?] entries | Repeat the same launcher with increasing follow-ups until rejection. For each uncertain rule retain the matching program record and a replay isolating that condition. |
