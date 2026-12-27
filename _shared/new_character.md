# Bring in a new character

For a person with their own copy of a game, or an agent helping them. Work through it in order. Paul from Tekken 8 is the finished example.

The same path as commands and clicks: `by_hand.md`. The result of `build_character.py` is the first version; what follows here makes it complete.

## Which case is it?
| Case | What is new | Work |
|---|---|---|
| Another fighter from a game already in `games/` | `characters/<name>/` | Data and tuning; the readers exist |
| A fighter from a new game | also `games/<game>/` and readers for its formats | Stages 1-3 need new code |

Tekken 8's readers have only been used on Paul. Expect Paul-only values in them (see `code_map.md`).

## 1. Set up
1. Copy `games/_template/` to `games/<game>/` (new game only). Then `.\pipeline new <name> <game>` makes `characters/<name>/`.
2. Fill in `intake.md` and `game.md` as far as you can. "Unknown" is a valid answer; a guess is not.

## 2. Find out early whether it can work
Answer these before any long work. A "no" to one of the first three stops the character or changes the plan.

| Question | Why |
|---|---|
| Can you export the model **with its skeleton and weights**? | Without weights the body has to be rigged again |
| Can you read its **animations** as bone rotations per frame? | The hardest part of most games; test one clip first |
| Is the skeleton human, 1.2-2.6 m tall? | The engine moves clips between human skeletons only |
| Where do **frame data** come from: the game's files, a wiki, or counting frames in a recording? | Decides how stage 3 is done |
| Does the game run at 60 fps? | The engine does; other rates must be converted |
| Is it 2D, or sprite based? | Then there is no model or motion to extract; this pipeline has no path for it yet |
| Which systems have no equal in the engine (tag partners, assists, weapons)? | FightingEngine is one against one; decide what to leave out |

## 3. One thin slice first
Take **one idle, one walk, one jab and one launcher** through every stage until they play in the editor. Problems with scale, bone direction,
hand poses and materials show up here, with four clips instead of two hundred.

Build the slice with `05_generate/tools/build_character.py` and a move table of two rows. It fills the rest.

### Fill the gaps
Moves the character doesn't have, or you don't have yet, are borrowed: `"fill": "paul"` in the recipe takes them from Paul (retargeted, needs his exported
files), `"fightman"` from the engine's own fighter. `characters/<name>/borrowed.md` lists them after each build. Ask the user which one they want.

### Optional, once per game: a training dummy
Bring in the game's default player 1 character with a small table first, then `05_generate/tools/make_dummy.py`. Ask the user if they want it; without one, test
against FightMan or TekkenDummy.

## 4. Stages
| Stage | For a new game you write | Then check |
|---|---|---|
| 1 Extract | the export steps in `game.md` | nothing missing in the list |
| 2 Normalize | readers for its model, clips, textures, sound | the slice plays in Blender, right size and direction |
| 3 Spec | a builder that writes `_shared/spec_format.md` | every move has clip, start-up and level, each with a source |
| 4 Blender | weight clean-up for its helper bones, if any | the add-on's model check is clean |
| 5 Generate | names and defaults only (`code_map.md` lists what is still fixed) | 0 lint errors; the slice plays in the editor |
| 6 Mechanics | the game's own rules | one test per rule |
| 7 Test | its test cases | regression saved, then tested by hand |

## 5. Lessons from the first character
- Get the game's **own cancel or link data** if you can. A wiki gives frames, not which move leads to which.
- Hit reactions guessed from one letter of a wiki note were wrong often. Take normal hit, counter hit and airborne hit separately.
- Movement states need the character's attacks too, or moves only come out when standing still.
- Damage must be scaled to 100 health.
- Hand poses and helper bones are often stored apart from the main animation.
- Check common hit sounds early: they may not be in the character's own files.
- Write down every wrong turn as a symptom row. The next game will hit the engine ones again.
