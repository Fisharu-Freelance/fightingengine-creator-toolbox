# Jessica: plan for an original fighter
Written 29 December 2026. See [CT-008 build and checks](README.md) for the FightMan prototype. The user's wish: a muscular woman with long red hair tied up, an outfit inspired by The King of Fighters, 2D gameplay in a 3D environment like Donald and Terry, a move list that borrows heavily from KOF.

**Goal:** the first complete fighter made only from our own material, so that she can lie in the repository, playable, and anybody may use and change her. That decides every choice below: **we take over how KOF plays, never its files, motions, sounds, names, logos or a costume of one of its characters.**

"KOF's example" is read as Terry's build: the KOF: Maximum Impact rules in `games/kof_maximum_impact/`. FightingEngine itself has no KOF example.

## 1. Who she is
| Thing | Proposal |
|---|---|
| Person | adult, about 30; ex-wrestler and dock worker who enters the tournament for the prize money and enjoys every fight |
| Body | 1.84 m, broad shoulders and back, strong arms and thighs, a real athlete's build |
| Hair | long, deep red, tied high; the tail reaches the shoulder blades and swings (6 bones) |
| Outfit | KOF's 90s street style, own design: short white bomber jacket with rolled-up sleeves and black trim, black athletic top that covers her, high-waisted dark red fight trousers with a white side stripe, belt, wrapped fists with fingerless gloves, heavy boots |
| Mark | her own emblem on the back of the jacket (an anchor with a flame) |
| Attitude | confident, grins, never hurried. Rolls her shoulders in the intro, flexes and winks at the camera when she wins |
| Not allowed | a costume, emblem, pose or colour set that points to one existing character |

## 2. How she plays
See [combat rules and checks without game files](rules.md) for step 2.

**Rushdown first (user, 29 December 2026), with one tool of every classic KOF kind.** She wants to be close and stay there: fast run, low quick hops, light attacks that leave her in front, a three-part rush that asks a question at every step. Her weak side is distance: the wave is slow and only controls the floor, and her uppercut and heavy rush are open when guarded.

| KOF kind | Her move |
|---|---|
| Rush in parts | Riptide |
| Shoulder charge | Harbor Rush |
| Ground projectile | Ground Swell |
| Rising anti-air | Uppercurrent |
| Spinning kick over lows | Capstan Kick |
| Dive from the air | Gull Dive |
| Command throw | Anchor Drop |
| Counter stance | Breakwater |
| Overhead and low out of normals | Hammer Elbow, Shin Breaker |
| Running super, throw super, big finisher | Tidal Break, Deep Six, Red Tide |

**Buttons:** 1 light punch, 2 heavy punch, 3 light kick, 4 heavy kick (D, F, C, V), as Terry and Donald.

| System | From KOF | Her version |
|---|---|---|
| Movement on one line | run, short hop, jump, backstep | the same; run with f, f and hold, hop by tapping up |
| Third dimension | sidestep and roll (Maximum Impact) | sidestep on Z and X as everybody here, roll with f or b + 1+3 |
| Cancels | normal > command normal > special > super | the same, on hit and on guard |
| Power | three stocks, filled by hitting and being hit | the same |
| Guard | guard gauge, counterattack and roll out of guard for one stock | the same |
| Combo damage | 100, 90, 80, 70, then 50 % | the same rule |
| Throw break | - | our common one: D or F, both for the command throw |
| Air | a normal hit in the air resets | the same; only launchers allow a juggle |

## 3. Move list (first draft)
Start-up in frames, damage of 100 health before the fairness factor. Own numbers in KOF's usual range, not copied from Terry; they change after the simulator.

| Move | Input | Start-up | Damage | Job |
|---|---|---|---|---|
| Light punch, light kick | 1, 3 | 5, 6 | 3 | quick, chain into each other |
| Heavy punch, heavy kick | 2, 4 | 8, 10 | 7, 9 | reach, can be cancelled (2) |
| Crouching set | d + 1, 2, 3, 4 | 5, 8, 6, 9 | 3, 7, 3, 8 | d+2 anti-air, d+3 low, d+4 low sweep |
| Jump and hop set | in the air 1, 2, 3, 4 | 5 to 9 | 4 to 8 | 4 reaches behind her, 2 from a hop is the main attack from above |
| Hammer Elbow | f + 2 | 18 | 7 | overhead; after a normal faster but no overhead |
| Shin Breaker | df + 4 | 13 | 6 | low, moves forward |
| Strings | 1, 1, 2 and 3, 3, 4 | 5, 6 | 11, 13 | easy confirms |
| **Ground Swell** | d, df, f + 1 / 2 | 14 / 18 | 7 / 9 | wave along the floor, short / long |
| **Riptide** | d, df, f + 3, up to three times | 11 | 4 + 4 + 7 | rush in three parts; the last with 3 = low, 4 = overhead, 2 = safe when guarded. Can be delayed |
| **Harbor Rush** | d, db, b + 1 / 2 | 13 / 19 | 9 / 12 | shoulder charge; heavy one hits a wall |
| **Uppercurrent** | f, d, df + 1 / 2 | 5 / 6 | 9 / 13 | rising uppercut, safe from attacks at the start, open afterwards |
| **Capstan Kick** | d, db, b + 3 / 4 | 16 / 21 | 8 / 11 | spinning kick over low attacks; 4 allows a juggle |
| **Gull Dive** | in the air d, db, b + 3 / 4 | 10 | 7 / 9 | steep / long dive kick, keeps the pressure when it hits low |
| **Breakwater** | d, db, b + 1+2 | 4 | 12 | counter stance against high and mid, throws the attacker down; loses to lows and throws |
| **Anchor Drop** | b, db, d, df, f + 1 | 6 | 16 | command throw, D and F together break it |
| Throws | f or b + 2 or 4, close | 5 | 10 | forward, over the shoulder |
| **Tidal Break** (super) | d, df, f, d, df, f + 2 | 8 | 22, 1 stock | three heavy punches, the last one throws far |
| **Deep Six** (super) | d, db, b, d, db, b + 4 | 10 | 34, 2 stocks | kicks up, catches, slams into the floor |
| **Red Tide** (finisher) | d, df, f, d, df, f + 1+2 | 12 | 45, 3 stocks | a wave of her own strength in a wide circle |

Test combos: d+3, d+1, Riptide (all three); d+3, d+1, Harbor Rush; hop 2, 2, f+2, Uppercurrent; 2, Capstan Kick (4), Uppercurrent; 2, Harbor Rush (2) at the wall, Tidal Break. Limit as for everyone: about 75 % with full power, without the wall.

## 4. Where everything comes from
| Part | Source | Check first |
|---|---|---|
| Concept pictures | made for this project, front, side, back, face; the user picks one of three | no resemblance to an existing character |
| Body, clothes, textures | Meshy from the chosen picture, or a modeller | the terms of the user's Meshy plan: who owns the result, may it be passed on? Free plans often differ |
| Animations | own poses for every attack, CC0 clips for the rest; see 4b | the license file goes next to each clip |
| Movement, hits, falls, getting up | FightingEngine's sample fighter on the player's own PC, copied in by the build | its files are not put in our repository |
| Voice and sounds | CC0 recordings or a person who agrees in writing | keep source and license of every sound |
| Effects | own code, as Terry's flames | Terry's own effect pictures stay out |
| Not used | any clip, model, texture, sound or table taken out of KOF, Tekken, DIO or another game | the submission check plus `sources.csv`, one line per file: source, author, license |

License proposal: code MIT, her assets **CC0** (anybody, for everything). The user decides that before the first upload.

## 4b. Animations
Inputs (d, df, f + punch and so on) are free to use; this is about the animation clips. Licenses looked up on 29 December 2026.

| Source | Used for | May the clip lie in our repository? |
|---|---|---|
| **Own key poses in Blender** | all normals, specials, throws, supers, intro, win: about 45 clips | yes, ours |
| [Universal Animation Library 1](https://quaternius.com/packs/universalanimationlibrary.html) and [2](https://quaternius.com/packs/universalanimationlibrary2.html) by Quaternius | idle, walk, run, jump, rolls, melee swings as a start for own poses | yes, CC0 by their pages. Part of each is free, the rest is paid |
| FightingEngine's sample fighter | being hit, falling, getting up, guard | not needed: the build copies it from the player's own installation |
| [Meshy's animation library](https://www.meshy.ai/animation-library/fighting/punching) | only trying things out | unclear: paid plans allow commercial use, passing clips on wasn't found |
| Mixamo | no | using them inside a game is allowed; passing on the files is refused according to Adobe's forum |
| Terry, Tekken, DIO or other games | no | no |

Candidate clips in the free Standard GLBs. Names are from this [third-party inventory](https://github.com/Sunghwan0112/spritecast/blob/main/skills/spritecast/motions/README.md); Quaternius's pack pages describe both libraries as CC0. No clip files were downloaded or added.

| Clip | Library | License | Use |
|---|---|---|---|
| Idle_Loop | Universal Animation Library 1 | CC0 1.0 | Main neutral idle reference |
| Walk_Loop | Universal Animation Library 1 | CC0 1.0 | Main walk reference |
| Walk_Formal_Loop | Universal Animation Library 1 | CC0 1.0 | Alternate upright walk reference |
| Jog_Fwd_Loop | Universal Animation Library 1 | CC0 1.0 | Jog/run reference |
| Sprint_Loop | Universal Animation Library 1 | CC0 1.0 | Fast run reference |
| Jump_Start | Universal Animation Library 1 | CC0 1.0 | Jump takeoff |
| Jump_Loop | Universal Animation Library 1 | CC0 1.0 | Airborne loop |
| Jump_Land | Universal Animation Library 1 | CC0 1.0 | Landing |
| Roll | Universal Animation Library 1 | CC0 1.0 | Evasive roll reference |
| Idle_FoldArms_Loop | Universal Animation Library 2 | CC0 1.0 | Optional folded-arm idle pose; not neutral |
| NinjaJump_Start | Universal Animation Library 2 | CC0 1.0 | Optional stylized/parkour jump takeoff, not the basic hop |
| NinjaJump_Idle_Loop | Universal Animation Library 2 | CC0 1.0 | Optional stylized airborne loop, not the basic hop |
| NinjaJump_Land | Universal Animation Library 2 | CC0 1.0 | Optional stylized/parkour landing |

The listed free UAL2 clips have no plain walk, run, or roll: `Walk_Carry_Loop` is prop-specific and `Zombie_Walk_Fwd_Loop` is stylized, so neither is selected. The converter reads a local GLB and emits source-armature-local tracks; it does not retarget them to Jessica's future rig. The clips are pose references until a retarget or pose pass is done.

**An own attack:** 3 to 6 key poses (wind-up, strike, hold, back), held as long as the move table says, short blends between them: Donald's way, which suits 2D gameplay. The strike pose comes first and is judged by its silhouette from the side.
**Decided (user, 29 December 2026):** Claude poses the attacks; no filming.
**Trial first:** light punch, heavy kick and Uppercurrent. The user looks at these three before the others are made.

## 5. Steps
| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Decide look and license (name: Jessica, the user, 29 December 2026); three concept pictures | user, Meshy | one picture chosen |
| 2 | **Thin slice with a stand-in body:** the KOF rules for a fighter without KOF files. `kofmi_system.py` reads tables, but takes hit reactions, flights and effects from Terry's clips; let it borrow FightingEngine's reactions instead | Claude | FightMan's body does 1, 2, Harbor Rush, hop, run and one super in the simulator, in a copy without game files |
| 3 | Terry unchanged after step 2 | Claude | regression shows no change |
| 4 | Body: 20,000 to 30,000 triangles, one 2048 texture, standard skeleton, own bones for hair and jacket; prompt and numbers: `meshy_prompt.md` | Meshy, user checks | bends cleanly in idle, high kick and crouch |
| 5 | Motions, most seen first: idle, walk, run, hop, the 12 normals, then specials, throws, supers, intro and win | Claude, Blender | every pose looked at from the front and side |
| 6 | Full move table, power, guard gauge, throws | Claude | `errors: 0`, her `tests.txt` clean, the combos above connect |
| 7 | Fairness factor against Paul, pairings against everyone | Claude | shown to the user |
| 8 | Voice, sounds, effects, portrait | user, Claude | `sources.csv` complete |
| 9 | Test by hand, then upload with `pipeline jessica` as the ready example | user, Claude | builds in a fresh copy without any game |

**Start with step 2:** it costs no Meshy credits and shows whether the KOF rules work without the game. Concept pictures can be made at the same time.
**Risks:** the motions are the biggest job, about 65 clips; key poses in 2D timing keep it possible. The tail of hair and strong arms can go through each other in the uppercut. AI-made models can't be protected by copyright everywhere, which doesn't matter for CC0.

## 6. Open questions for the user
1. Is CC0 right, or should people have to name you (CC BY)?
2. When: after the QA 3.2 faults (proposal), or before Skullomania?
