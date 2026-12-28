# Anti-airs for fighters whose game has none

Rules 8 and 9 of the [Fisharu Fairness System](fairness/README.md). The generic anti-air is called **Rising Counter**.

**Nothing here has run in the engine yet.** For matches between 3D fighters and 2D-style jumpers ([2D moves](2d_style_moves.md)).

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
- Protection: `NotHitBy`, level mid and high, one frame long and repeated, with the condition that the opponent is in an `air` state. It ends by itself when they land.
- Condition: `"opponent": {"from": [...]}` with the list of `air` states, as the wall routes do. Better, if it works across fighters: a tag on the jump (`StateTag`).
- Reach: a second hit with `targets = ["airborne"]`.
- Reward: the low parry's damage rows.
- One switch per fighter in the mechanics file: `anti_air`: move, generic or designated, against cross-ups or not, first protected frame, extra reach, on or off. It can also be set by hand.

## Tests
| # | Test | Expected |
|---|---|---|
| A1 | jump attack against the move pressed 18 frames after take-off | jumper is hit, defender is not |
| A2 | pressed 3 frames before contact | defender is hit |
| A3 | empty jump, defender guesses | jumper can punish |
| A4 | jump to the other side, against the generic one | hits only while the jumper is in front or above, otherwise misses |
| A8 | the same against a designated cross-up anti-air | hits |
| A9 | each candidate against a front jump and a cross-up, started 18 frames after take-off (the somersault: also from inside Deep Dive); measure the limb's path | shows whether it is in time and reaches behind him; the best one is proposed to the user |
| A10 | combo after an anti-air qcb+1+2 or db+2 | short combo, no tornado extension; his normal tornado combos stay unchanged |
| A11 | jab and upward punch against the same jumps, pressed 12, 18 and 24 frames after take-off and 3 before contact | the jab wins later presses, but its combo is worth clearly less |
| A12 | jab pressed over and over while the opponent jumps in | must not stop every jump; if it does, less reach |
| A13 | normal jab strings and juggles | no change |
| A5 | Paul against Alice, whole regression | no line changes |
| A6 | opponent's hopkick | no protection |
| A7 | juggled opponent (airborne, but not jumping) | no protection, no extra reach. **Needs care:** `airborne` alone is true here too |
