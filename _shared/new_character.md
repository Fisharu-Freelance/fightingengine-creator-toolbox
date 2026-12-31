# Bring in a new character

For a person with their own copy of a game, or an agent helping them. Work through it in order. Paul from Tekken 8 is a worked example with outstanding checks in `characters/paul/edit_list.md`.

The same path as commands and clicks: `by_hand.md`. The result of `build_character.py` is the first version; what follows here makes it complete.

## Which case is it?
| Case | What is new | Work |
|---|---|---|
| Another fighter from a game already in `games/` | `characters/<name>/` | Check [route coverage](by_hand.md#plan-an-import-without-ai) before relying on existing readers |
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

### Then research the game's rules (required, once per game)
Every game has its own system: guard, meters, scaling, stun, throws, forms. Write `games/<game>/system_mechanics.md` from the template before stage 6, with
numbers and sources. The game's own files beat a wiki. Use guides for what the files don't show, and to check your formulas on two or three moves. Leave out the original's training mode: the engine has its own. Try each unusual rule once on a copy of FightMan in the simulator. **Never let the first character's rules
stand in for the new game's**: borrowed moves are fine, borrowed rules are not.

## 3. One thin slice first
Take **one idle, one walk, one jab and one launcher** through every stage until they play in the editor. Problems with scale, bone direction,
hand poses and materials show up here, with four clips instead of two hundred.

Follow [the manual guide](by_hand.md) for export, move entry, command steps and editor checks.
Build the slice with `05_generate/tools/build_character.py` and a move table of two rows. It fills the rest.

### Fill the gaps
Moves the character doesn't have, or you don't have yet, are borrowed: `"fill": "paul"` in the recipe takes them from Paul (retargeted, needs his exported
files), `"fightman"` from the engine's own fighter. `characters/<name>/borrowed.md` lists them after each build. Ask the user which one they want.

**Anti-air:** no move of their own against jump-ins? Then the generic one applies until the creator designates a move: `anti_air` in the recipe. Jumps in 2D style (fixed arc, jump attacks)? `"jumps_2d": true`. Both: [anti_air.md](anti_air.md).
**Specials and supers in 2D style:** columns `rules`, `level`, `freeze`, `boxes`, `flight`, `leap`, `safe` and `shot` (thrown things) in the move table; `chains`, `held`, `looks`, `bombs`, `limits`, `air_jump` and `blend_frames` in the recipe: [2d_style_moves.md](2d_style_moves.md).
**What was borrowed, step by step his own** (blocks under `sheet` in the recipe; each tool's first lines explain its block and the way by hand):
| Block | Tool | Gives him |
|---|---|---|
| `motions` | `motions.py` | own poses for being hit, falling, lying, getting up, jumping, rounds. Way over the floor and length stay the engine's, so combos keep working |
| `throws` | `throws.py` | own throws from the front, behind, against crouching and in the air; with `guard` and `cost` a super that catches |
| `power`, `supers` | `supers.py` | a power gauge and what the supers cost |
| `chain_push` | `build_character.py` | `{"paths": ["d,db,b,d,db,b+3"], "speed": 0.012}`: hits inside these strings push less, so the next hit still reaches |
| `voice` | `voices.py` | voice and move sounds, pain, knockout, win |

### Optional, once per game: a training dummy
Bring in the game's default player 1 character with a small table first, then `05_generate/tools/make_dummy.py`. Ask the user if they want it; without one, test
against FightMan or TekkenDummy.

## Controls, forms and costumes
Tried in the engine on copies of FightMan (2026-12-27). `build_character.py` doesn't do these yet; the first character that needs one adds it.

| Topic | Default | How |
|---|---|---|
| Buttons | the original game's | 16 are free (`button_names`). List them in `characters/<name>/README.md` |
| Guard with a button | as in the original | `guards_by = state`, and a state with `holds_guard = stand` or `crouch`, entered with the button held and left with `released`. The engine's field `guard_button` did nothing |
| Transforming | one character | `sheet.forms` in the recipe; `build_character.py` builds each form and `merge_form.py` puts them together. Result: second model under `forms` in `character.json`, skeleton and hitboxes in `internal/rules/12-forms.ferules`, `form = <id>` in each of its states. Every form has its own moves |
| Staying transformed | until the game says otherwise | every hit ends in the first form's `idle`. Keep a gauge, for example `beast`; an event on frame 0 of `idle` sends the fighter to the form's idle while it is 1. Turning back goes through a state that sets it to 0 |
| Hit reactions of a form | automatic | the engine moves them onto the form's skeleton. Lying and getting up are still the first form's: make own ones |
| Costumes | all of them | `sheet.costumes` in the recipe, then `build_character.py <recipe> --costume 2`: one list entry per costume: own model (`character`), same moves (`combat`). Chosen before the match. Each model needs all clips under the same names |
| Rebuild while the character is open in the editor | build a copy: `build_character.py <recipe> --project <Name>-test` | same moves, its own entry; delete it later |
| Outline and other doubtful looks | on, with a switch | own mesh part; leave it out in the recipe, or hide its material slot with a `Visibility` controller (from the manual, not tried) |

## 4. Stages
| Stage | For a new game you write | Then check |
|---|---|---|
| 1 Extract | the export steps in `game.md` | nothing missing in the list |
| 2 Normalize | readers for its model, clips, textures, sound | the slice plays in Blender, right size and direction |
| 3 Spec | a builder that writes a spec following `_shared/spec_format.md` | every move has clip, start-up and level, each with a source |
| 4 Blender | weight clean-up for its helper bones, if any | the add-on's model check is clean |
| 5 Generate | names and defaults only (`code_map.md` lists what is still fixed) | 0 lint errors; the slice plays in the editor |
| 6 Mechanics | the game's own rules, from `games/<game>/system_mechanics.md` | one test per rule |
| 7 Test | its test cases: `characters/<name>/tests.txt`, one per line, `name = P1 inputs \| P2 inputs`; the regression picks them up by itself | regression saved, then tested by hand |

## 5. Lessons from the first character
- Get the game's **own cancel or link data** if you can. A wiki gives frames, not which move leads to which.
- Hit reactions guessed from one letter of a wiki note were wrong often. Take normal hit, counter hit and airborne hit separately.
- Movement states need the character's attacks too, or moves only come out when standing still.
- Damage must be scaled to 100 health.
- Hand poses and helper bones are often stored apart from the main animation.
- Check common hit sounds early: they may not be in the character's own files.
- Write down every wrong turn as a symptom row. The next game will hit the engine ones again.
