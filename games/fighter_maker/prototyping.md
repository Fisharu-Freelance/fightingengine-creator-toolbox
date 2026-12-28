# Fighter Maker's stock moves as a prototyping kit for original characters

Question: can you pick ready-made attacks from Fighter Maker, get an original character playable quickly, and replace the animations later?

## Verdict
**Yes, for private prototypes, and it is better at that than anything else at hand.** The library is large (about 720 strikes), every attack comes with frames, damage, level, hit bone and reaction, and all fighters share one simple human skeleton, so attacks from different styles can be mixed. **It is not usable today on your own model:** the tools read it, but the step that puts the motions on another body is missing. That is a medium-sized job. Use it for *what a move does*; treat the look and the frame advantage as placeholders.

How sure each statement is: **[M]** measured from the disc's files, **[N]** from this folder's notes or tools, **[W]** from the web, **[E]** engine manual, **[G]** a guess. Nothing was run in FightingEngine or compared with the running game for this page.

## What is usable
| Part | State | Why |
|---|---|---|
| Strike motions and their data, 20 styles | **now** (as files) | read without errors for all 20 styles [M] |
| Input, start-up, active, recovery, damage, level, reach | **now** | in the same record [N] |
| Playing the motions on your own model | **with work** (medium) | needs a motion library with a T or A pose, see "The path" |
| First follow-up of a string | **with work** (small) | the build's table takes one follow-up; the draft table must be converted |
| Longer strings (93 of 353 follow-ups can only be reached from another follow-up) | **with work** (medium) | the table does not chain further |
| Hit reactions | **with work** (small) | translate the names to FightMan's (`float` to `upper_launch`, for example) |
| Throws (79) | **with work** (medium) | both motions are there; range, escape and distance are not decoded |
| Moves with the back turned (63), from crouching (8), while running (4) | **with work** (medium) | the move table has no such inputs |
| Steps, dashes, rolls, getting up | possible, but **borrow instead** | FightMan's fit the engine already |
| Fighter Maker's bodies for an original character | **not needed** | most cannot be read yet [N], and you have your own model |
| Fingers, face | **not there** | five fixed hand shapes; no finger or face motion [N] |
| Sounds by fighter | **not there** | one shared bank of 46 sounds [N] |

## 1. What is in the library
Counted over the 20 finished styles. A 21st, `JUNK`, looks like leftovers from development; left out. [M]

| Group | Number | Notes |
|---|---|---|
| Strikes | 721, of which 670 do damage | 703 motions are distinct; the other 51 are steps, ducks, feints and stances |
| - by body part | 340 hand, 266 leg or knee, 28 elbow or forearm, 36 body or head | by the hitting bone |
| - by height | 339 mid, 215 high, 116 low | |
| - by start | 276 standing, 323 follow-ups, 63 back turned, 8 crouching | the 670 that do damage |
| - special guard rules | 33 unguardable, 52 break standing guard, 9 break crouching guard | |
| - launchers | 155 with the reaction `float` | on a standing victim hit from the front |
| Throws | 79 | a motion for each of the two fighters |
| Basic motions | 21 a style (420; 337 distinct) | stance, guard, steps, dashes, run, rolls; **no plain jump** |
| Win and lose | 2 a style | |
| Shared by all | 29 reactions, 22 getting up | |

721 strikes and 79 throws make 800, the number a web search gives for the game's library [W]. No counters or parries were identified as a type of their own.

**Styles:** karate, kenpo, taekwondo, muay thai, kickboxing, kung fu, capoeira, sambo, two kinds of jujitsu, wrestling (three), boxing, shoot fighting and others, 29 to 40 strikes each.

**One skeleton:** each style has its own files, but all use the same 15 bones, and the game's editor puts any motion on any body [N].

**Not decoded:** throw range, escape and distance; units of the throw-up values; a few bytes of the strike record; computer opponents [N]. Block stun and hit stun are **calculated** from damage, so `on_block` and `on_hit` are too [N].

## 2. Does it cover what a fighter needs?
| Need | Covered? | Evidence [M] |
|---|---|---|
| Jab | 19 of 20 styles | high hand attack from standing, first hit on frame 8 to 12. Taekwondo has only a high kick, frame 10 |
| Mid, low | all 20 | fastest mid: frame 8 to 15; fastest low: 11 to 18 |
| Launcher | 18 of 20 styles from standing | the other two can take one from another style |
| Strings | all 20 | 353 follow-ups with link frame and input window; chains of up to 7 moves |
| Throws | all 20, 1 to 6 each | need the missing distance |
| Walk, dash, sidestep, jump, crouch | partly, no jump | borrow from FightMan |
| Reactions, falling, getting up | present | borrow from FightMan; Paul adds kicks and rolls from the floor |

`"fill": "fightman"` or `"paul"` in the recipe already does this borrowing. Only Paul brings ready-made throws.

## 3. Quality
- **Rate:** 60 steps a second [N, not measured in the running game]. A strike has 12 stored poses (median), each held about 5 frames; the game moves between them, and the tool writes one entry for every frame. In over 99% of the stored easing values the motion between poses is even, which gives a slightly mechanical look.
- **Joints:** 15 (pelvis, chest, head, two sets of upper arm, forearm, hand, thigh, shin, foot). One spine joint, no neck, collarbones, toes or fingers. The engine needs exactly these parts; neck, second spine bone and collarbones are optional [E]. So it should retarget, with stiff shoulders and back [G].
- **Snap:** the fastest joint turns 59 degrees or more in a single frame in half of the strikes. In the same measure Skullomania's strikes have a median of 76 and Paul's exported Tekken moves 54. Snappier than Tekken, not broken.
- **Bending the wrong way:** knees in 57 and elbows in 125 of 86,318 checked joint frames each. Practically clean.
- **Travel** is stored separately and sits on its own `Root` bone. Low feet drift about 1 cm a frame (median), so expect some sliding.
- **Height fits the label:** centre of the hit, median: high 122 cm, mid 98, low 25 on a 1.80 m body.

### Sample of ten
Worked out on Skullomania's proportions (1.80 m). Reach and height = furthest point of the hit's centre, reach includes the step forward. [M]

| Move (style) | Input | First-last hit | Free at | Level | Damage of 200 | Reach / height, cm |
|---|---|---|---|---|---|---|
| Jab (freestyle) | H | 8-9 | 22 | high | 10 | 110 / 117 |
| High Kick (taekwondo) | H | 10-11 | 27 | high | 12 | 125 / 130 |
| Middle Kick (muay thai) | M | 13-15 | 39 | mid | 22 | 180 / 106 |
| Low Kick (karate) | L | 12-13 | 43 | low | 15 | 146 / 73 |
| Spinning Uppercut (karate) | d,f+M | 15-18 | 64 | mid | 35 | 146 / 199 |
| Tiger Knee Attack (muay thai) | d,f+M | 14-16 | 46 | mid | 28 | 153 / 143 |
| Somersault Kick (lucha libre) | u,u+M | 12-14 | 77 | mid | 40 | 116 / 99 |
| Body Check Dash (pit fighting) | b,f+M | 11-13 | 58 | mid | 40 | 249 / 99 |
| Tiger Shoulder (kung fu) | u,u+M | 14-17 | 61 | mid | 50 | 149 / 106 |
| Double Jump Kick (capoeira) | f,f+H | 22-25 | 60 | high | 40 | 214 / 157 |

All ten make sense: in nine the hitting part is fastest within one frame of the hit (the body check peaks earlier, during its dash).

**Balance is not a good starting point.** Of 634 moves with a calculated value, 326 leave the attacker ahead when blocked and 186 by 8 frames or more, enough for the fastest jab [M]. Keep start-up and recovery, and set block and hit advantage yourself.

## 4. Compared with the alternatives
| Source | Better than Fighter Maker | Worse |
|---|---|---|
| FightMan and the engine's motions | works now, no retargeting problems; movement and reactions complete | 142 entries, but only about a dozen attacks [E]; everyone plays the same |
| Paul's Tekken clips | much finer motion with fingers; measured data; real throws | one fighter, one style; another game's assets too |
| Mixamo | modern motion capture, free in games, but raw files may not be passed on [W: forum summary of Adobe's terms] | no hit frames, damage or strings: you set them by eye |
| Quaternius Universal Animation Library | CC0, 120+ motions, may be released [W] | general game motions; which punches and kicks it holds was not checked |
| CMU motion capture | large | cleaning needed; its exact terms could not be read here |

**Fighter Maker is best** for trying out a whole move list, a fighting style or strings in the first days. **It is worse** as soon as looks matter, for movement and reactions, and for anything you want to publish.

## 5. The path to a prototype kit
Two findings make this shorter than it sounds. The engine retargets through a **motion library**: a skeleton without a body, a reference pose, and clips. And `05_generate/tools/build_dummy.py`, function `library()`, already writes one from Paul's clips without opening Blender [N].

### By hand, with today's tools (untested)
1. Extract a style on a body that can be read: `fm_extract.py <image> "KARATE=SKULLO" karate 01_extract/raw/fighter_maker` (`EXTRACT.md`).
2. Choose moves in `moves/moves.csv`; look at one with `fm_preview.py --clip <name>`.
3. Make a Blender file of that body with the pipeline's `model` step. In the engine's add-on use **Edit the pose** to raise the arms to a T pose, then **Save motions only**.
4. Import the `.femotion` file into your character in the editor. Link each clip to a move and type in the numbers from the table.

Fine for five to ten moves, slow for thirty.

### New tools, in this order
| # | Tool | Does | Size |
|---|---|---|---|
| 1 | Motion library writer | turns chosen clips into a library with a calculated T pose, like `library()` does for Paul | small to medium; **the only real risk** |
| 2 | Catalogue | one table of all 20 styles with filters (level, start-up, reach, reaction) and a small picture or moving stick figure | small to medium |
| 3 | `build_character.py`: clips from a library | uses library clips on your model; translates bones, inputs, reaction names and string parents | medium |
| 4 | Longer strings, back-turned and crouching moves, throws | extends the move table | medium each; not needed for a prototype |

Why 3 is needed: the build expects clips made for the model's own skeleton. Checked on Skullomania's draft table (34 rows): 29 complaints, mostly strings that name their parent by name instead of input, moves with several parents, and `BT`, `WC` and `run` inputs. Eleven of its reaction names do not exist in the engine.

**With all three:** choose rows in the catalogue, copy them into `characters/<name>/moves.csv`, build, play, and later replace the `clip` column row by row. By hand that is spreadsheet work; an assistant can pick rows from a description ("fast kicker, two lows, one launcher") and tune the numbers. Your model still needs its own skeleton and weights (`_shared/by_hand.md`).

## 6. Rights, in brief (facts, not legal advice)
- The motions are part of a commercial game (ASCII, published by Agetec [W]). No permission to reuse them elsewhere was found; the manual was not available to check.
- For a private prototype you work from your own disc and share nothing.
- Before release, replace: every Fighter Maker clip (also edited ones), sounds, models and textures, and Skullomania himself, a licensed Street Fighter EX character [W]. Move names are easily changed too.
- The engine's licence lets you publish your own work; other content needs its own permission. Paul's Tekken clips must go as well. Terms for FightMan's own motions in a release were not found: ask.
- Keep a `source` note for each clip from the first day, so that nothing is overlooked later.

## Recommended next step
**A test with five moves** (small): tool 1 for Jab, Middle Kick, Low Kick, Spinning Uppercut and Body Check Dash on a copy of FightMan. If arms, legs and travel look right in the editor, build 2 and 3. If not, little is lost.

## Open questions
1. Does the engine retarget this 15-bone skeleton well, and how do the shoulders look? Only the test shows it.
2. Are 60 frames a second and the calculated stun right? Count a jab in the running game.
3. How far apart do the two fighters stand when a throw starts?
4. How should hands look? Suggested: a fist on every strike, set on your own model.

Sources [W]: [Fighter Maker, Wikipedia](https://en.wikipedia.org/wiki/Fighter_Maker), [Mixamo licence summary, Adobe forum](https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400), [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html).
