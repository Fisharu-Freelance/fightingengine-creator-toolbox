# Anti-airs for fighters whose game has none

Rules 8 and 9 of the [Fisharu Fairness System](fairness/README.md). The generic anti-air is called **Rising Counter**.

For matches between 3D fighters and 2D-style jumpers ([2D moves](2d_style_moves.md)).

## The problem
A 2D jump passes over lows and pokes and ends in an attack that beats crouching guard. 2D fighters answer with a rising uppercut. Most 3D fighters have no such answer,
because in their games nobody jumps in like that.

## The idea
Every such fighter already has an upward punch. **That move gains anti-air properties, but only while the opponent is in a 2D jump.** No new button, no new animation,
and nothing changes against a 3D fighter.

It is **generic until the character's creator designates a move**. The table shows where the generic one sits for now; none of these is designated yet.

| Fighter | Move | Game's start-up |
|---|---|---|
| Paul | d/f+2 (already launches) | 15 |
| Alice | 3P (the same input: down-forward and punch; does not launch by itself) | 13 |
| New fighter | the fastest upward mid, best on d/f + punch; none → a shared uppercut clip | aim for 15 or less |
| 2D fighters | none: they keep their own (Skullomania: Skullo Head) | - |

## Rules
| Part | Rule | Why |
|---|---|---|
| Works against | jump states and air attacks marked `air` (moves file), opponent in front | 3D hopkicks keep their own rules |
| Protection | from frame 6 to its last active frame, jump attacks pass through him | pressed on reaction it wins, at the last moment it loses |
| Reach | an extra hit area above the fist that hits only airborne opponents | the arc often passes above the normal one |
| Reward | **a short combo (user, 28 December 2026)**: launches; follow-ups scale like a low parry: 70 / 50 / 40 / 30% | a real risk for the jumper, but not a full combo |
| Miss | the move's normal recovery | an empty jump can punish a guess |

What the jumper can still do: land without attacking, jump over to the other side, change the arc (Skullo Dive), or attack early or late. So jumping stays a mix-up, not a free approach.

## To compare: a jab as the anti-air (the user's idea, 28 December 2026)
Every fighter has a jab, so this could replace the punch above as the generic one, or stay as a fast, weak second answer. The tests decide. Start values are proposals:
| | Upward punch | Jab |
|---|---|---|
| Paul / Alice | d/f+2, frame 15 / 3P, frame 13 | 1, frame 10 / P, frame 9 |
| Protection from the jump attack | from frame 6 | **none**: both can hit each other, timing decides |
| Extra reach against a jumper | above the fist | above the fist, smaller |
| Follow-ups | 70 / 50 / 40 / 30% | **heavy scaling: 40 / 30 / 20 / 20%** |
| Cross-ups | sometimes | no |

Why so little: a jab is safe, fast and pressed all the time, so many of these hits are accidents. If it pays well, jumping is never worth it.
The scaling counts only when the jab hits a jumper (`air` state). Jabs on the ground and in juggles stay as they are.

## Anti-airs that stop cross-ups
The generic one faces forward, so it hits a cross-up only when the jumper is still in front or straight above. A few moves may do better:
| | Rule |
|---|---|
| Who gets one | decided per fighter by balance or character variety, never automatic |
| Good candidates | the move swings in an arc over the defender's own head, from front to back |
| Even better | it already has high crush or armor in its original game; those frames are copied, not invented |
| Hit area | follows the limb over the head, so it covers above and behind as far as the motion really goes |
| Price (agreed by the user, 28 December 2026) | slower, more recovery, less reward or **a harder input** than the generic one: it wins against more, so it must cost more |

Suggesting candidates: look for high crush in the fighter's body frames and armor in their move list, then check the limb's path in the preview. The creator picks.

**Candidates to test** (not designated)
| Fighter | Move | For it | To check |
|---|---|---|---|
| Paul | qcb+1+2 (Unseen Gust, the 1+2 out of the sway; the user's idea) | the qcb input is the price: harder and later than d/f+2. Mid, hits on frame 16, already launches, -14 on block | does the arm really pass over his head? His data has no high crush and no armor for it. It is also his combo's tornado move: as an anti-air it must not give a full combo |
| Paul | db+2 (Shoot the Moon; user's idea) | mid, right forearm, frame 19-20, -11 on block. Slowest plain input, so the price is speed | same questions as qcb+1+2: the arm's path, no high crush in his data, also a tornado move. The easiest input of the three, so the most likely to be too strong |
| Paul | DPD.df+3+4 (Incomplete Somersault, the backflip kick out of Deep Dive; user's idea) | mid, right foot, hits for 6 frames (18-23), off the ground from frame 15 to the end. Heaviest price: only out of Deep Dive, -49 on block. Knocks down, so no combo to limit | does the foot pass over and behind him? Is there time to enter Deep Dive first, or is it only for a Paul who is already in it? |

## The jumper's half
| Rule for `air` moves | Start value |
|---|---|
| Crouches before leaving the ground, can be hit and thrown | 4 frames |
| Time in the air, fixed arc | at least 36 frames (KOF: Maximum Impact itself: 29 for a hop, 34 for a full jump) |
| Attacks per jump; no blocking in the air | 1 (Dive counts) |
| Landing after an attack that missed | 8 frames |
| Landing without an attack | 3 frames |

Check: 4 + 36 = 40 frames. Seeing the jump (about 18) + a 15-frame move = 33, so about 7 frames are left for the player. A shorter arc removes that room.

## In FightingEngine
`05_generate/tools/anti_air.py`, called at the end of every build. Only settings, no code per fighter:
| Setting | Where | Does |
|---|---|---|
| `anti_air` | Paul: `06_mechanics/mechanics_paul.json`; others: `sheet` in the recipe | the move, `on`, `cross_up`, `protect_from`, `reach`, `launch`, `follow_ups`, `gauges`; each is explained at the top of the tool |
| `"jumps_2d": true` | recipe of a fighter with 2D-style jumps | marks his jumps |

How it works:
- The jumper has a gauge `jumper` that is up only while he is in a jump of his own. Hit out of the air, he is in a reaction and the gauge is down, so juggled opponents don't count. 3D hopkicks don't have it.
- From `protect_from` on, his attacks pass through the defender (`NotHitBy` high and mid, renewed every frame), if he is in front.
- On the frame before the hit the move goes on as `<move>_aa`: bigger shape, only airborne targets, own launch. The normal move is untouched.
- Paul's reward uses the low parry's rules (tornado spent, 70 / 50 / 40 / 30%). Others get the row `follow_ups`.

## Results
Simulator, 28 December 2026, against Terry's forward jump + HP from 2.7 m (jump: 4 frames on the ground, about 34 in the air). "Frame" = when the button is pressed, counted from the start of the jump.
| # | Test | Result |
|---|---|---|
| A1 | in time | Paul's d/f+2 wins when pressed on frame 8 to 22, Alice's 3P on 18 to 26 |
| A2 | too late (frame 30) | the jumper hits him first |
| A3 | empty jump | hit as well if the answer is in time. Pressed on frame 26, Paul misses |
| A4 | the jumper comes down on the other side (from 2 m) | Paul's d/f+2 misses from frame 18 on, no protection from behind |
| A7 | second d/f+2 on a juggled opponent | normal move, no anti-air |
| A10 | reward | Paul: 7, then for example 2, d/b+2: 16 of 100. Alice: 4, then P,P: 13 of 100 |
| A5, A13 | normal strings and juggles | full regression |
| A6 | hopkicks | they have no `jumper` gauge |
| A9 | cross-up candidates, unchanged moves | none of the three stops a cross-up. From the front db+2 beats a jump when pressed on frame 6 or 12; qcb+1+2 and the somersault miss |

Permanent cases: `regression.py --only anti-air`.

## Finding a fighter's own anti-air
In this order (the user, 28 December 2026):
1. Moves the game's data marks as anti-air, or whose hit or reaction only works on airborne opponents.
2. What players recommend: search online for the game, the fighter and "anti-air". If a wiki refuses automated reading, ask the user to look; don't get around it.
3. Test every candidate against a jump-in: Terry jumps in with HP from 2.7 m, the press moves in steps of 4 frames.
4. Only if nothing is left: the generic one.

Tested without any help, press in frames after the jumper's start (wins / damage):
| Fighter | Move | Wins on | Players say |
|---|---|---|---|
| Alice | 6P (f+1) | 14-22 / 6 | not found |
| Alice | 8P (u+1) | 10-18 / 4 | listed as "uppercut" |
| Alice, rabbit | **8B (u+2)** | **10-22 / 11** | named as anti-air: sets up a juggle or wall combo |
| Alice, rabbit | 8P | 10-18 / 6 | |
| Alice, rabbit | 214B | loses on 10-30 | named as anti-air in Primal Fury; not in our build |
| Alice | 6K (f+3) | 10-14 / 7 | |
| Alice | 214K somersault | 10-14 / 8 | not found |
| Alice | 4P (b+1), 1P (db+1) | 14-30, 18-30 / 5 | not found; they hit when the jumper lands |
| Zaki | d/f+2 launcher | 14-22 / 6 | not named; in the air 6HP is praised |
| Zaki | 2; d+4 | 14-18 / 7; 18-22 / 6 | not found |
| Powered Akira | d/f+2 launcher | 10-22 / 6 | named as launcher, not as anti-air |
| Powered Akira | b+2 small launcher | 10-22, 30 / 5 | named as launcher, not as anti-air |
| Terry | Rising Tackle; d+HP | 14-18 / 4; 30 / 4 | |

So Zaki and Powered Akira need no generic anti-air. Alice neither: 8P early, 6P in the middle, 4P or 1P when the jumper lands. Her generic one is off since 28 December 2026. Players name two more: 8B ("sets up a juggle or wall combo if used as an anti-air") and 214B (as an anti-aerial attack; it can be jump-cancelled into an air throw). Source: a player's Alice analysis in the Primal Fury tier list thread, archive.supercombo.gg. Tested: 8B is her best one, as the rabbit only (B transforms her as a human); 214B loses.

## Open
- A9, settled for Paul: db+2 as a cross-up answer is dropped. It hits on frame 19, and a jumper who crosses over from 2 m has landed by then unless the press came by frame 14; a bigger hit area can't fix that. A move for this needs a fast start-up: d/f+2 (hits on frame 14 or so) with `cross_up: true` and reach 0.5 stopped the same jump on presses 11-23, without them on 11-17. Not built in: Paul has no cross-up answer, as a trait.
- A11, A12, tried in a test copy of Paul (28 December 2026, frame of the press after the jumper's start, tested every 3 frames): the jab with `protect_from: null`, reach 0.1, launch [2.2, 0.3, 7.2] wins on 17-20 from 2.7 m and 14-20 from 2 m, 3 damage. The normal jab wins on the same frames from 2.7 m; what the version adds is the launch and the scaling. Earlier or later the jumper wins or both miss. Own scaling 40 / 30 / 20 / 20% per move is written in `anti_air.py`; its follow-up damage isn't measured yet, and Paul's real build doesn't have the jab version.
- A8: no cross-up anti-air is chosen for anybody. That is fine (the user, 28 December 2026): having none can be a trait of the character, and one can be added later. Don't force one.
- Everybody needs an anti-air from the front (the user, 28 December 2026). Terry has no generic one because his game gives him his own: Rising Tackle and d+HP.
