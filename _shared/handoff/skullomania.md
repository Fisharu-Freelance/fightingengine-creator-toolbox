# Hand-off: Skullomania's model and 3D half

First read [ONBOARDING.md](ONBOARDING.md). The files under "Copy" are in the QA 2 package, folder `Claude work` (the training dummy in `Projects`, a match pack in `MatchPack`).

For a second computer or another assistant that knows nothing about this project. Written 28 December 2026.
**Goal:** Skullomania stands, moves and fights in FightingEngine with his Fighter Maker moves, and the converter for his Street Fighter EX2 Plus motions works.
**Not part of this:** his 2D half in the engine (jumps, supers, gauge, anti-airs). It is built on the main computer, because it uses the shared fighting rules.

On GitHub: [this brief](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/handoff/skullomania.md) · [Skullomania's folder](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/characters/skullomania) · [Fighter Maker](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/games/fighter_maker) · [Street Fighter EX2 Plus](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/games/street_fighter_ex2_plus) · [how to build a fighter](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/new_character.md)

## Set up the computer
Claude does it: [ONBOARDING.md](ONBOARDING.md), "set it up yourself". Branch: `skullomania-3d`.

## Copy to the second computer
| What | Size | Needed |
|---|---|---|
| `01_extract/raw/fighter_maker/` (model, 116 motions, moves, sounds, the disc files the tools read) | 18 MB | yes |
| `01_extract/raw/street_fighter_ex2_plus/` (voice, 199 motions, moves) | 6 MB | yes |
| `Projects/TekkenDummy` from the FightingEngine folder, to the same place there | 49 MB | no, a better sparring partner than FightMan |
| Your disc images of Fighter Maker and Street Fighter EX2 Plus | 468 and 427 MB | no, only to extract again. Then set `image` in his recipe |

Not needed: Paul's, Alice's and Terry's files. Set `"fill": "fightman"` in the recipe's `sheet`, so that missing basics come from the engine's own fighter; the main computer changes it back if wanted.

## Read
`characters/skullomania/`: `README.md`, `intake.md`, `open_items.md`, `build_plan.md`, `hybrid_plan.md`. Then `games/fighter_maker/game.md`, `system_mechanics.md`, `_shared/new_character.md`, `_shared/by_hand.md`.
Terry is the newest example of a whole fighter from another game: `games/kof_maximum_impact/tools/kofmi_system.py`, `characters/terry/`.

## Yours
`characters/skullomania/`, `games/fighter_maker/`, `games/street_fighter_ex2_plus/`. New tools go into the game's `tools/` folder.

## Work, in this order
| # | Step | Done when |
|---|---|---|
| 1 | T-pose version of model and clips (the model rests with the arms down; open item 5), height 1.76 m | `.\pipeline status skullomania` accepts the model; preview pictures show natural poses, feet on the floor |
| 2 | Model through Blender into the editor (stage 4; one step is done by hand in the editor) | he stands in the editor with the right size and colours |
| 3 | Stance, walk, sidestep, Jab, Front Kick, Low Kick, Uppercut | build says `errors: 0`; the moves hit in the simulator (`07_test/tools/simulate.py`) |
| 4 | The other strikes, the strings, four throws, sounds | each move and string played in the simulator; list the ones that differ from `moves.csv` |
| 5 | Converter for EX2 motions, 19 bones to 15 (`build_plan.md`, "Motions") | Crasher, Slider and Head on his model in Blender: feet right, hit frames right. No engine rules for them |
| 6 | Say which voice clip is which | needs a person who listens; fill in `sounds/index.csv` |

Stop and ask the user about: soft or hard joints (open item 6), anything his original games contradict each other in.
Don't run the full regression there: it needs Paul's files. Whether two computers give exactly the same results was never checked.

## Copy back
The model's `.blend`, `Projects/Skullomania-import` and `Projects/Skullomania`, and what changed in `01_extract/raw/`.

## Rules
- The public repository never gets game files, FightingEngine files, `.blend` files or personal data. Copy those between your own computers.
- Read `AGENTS.md` first, then the files under "Read". Look things up in the engine's manual (`SDK/Documentation/en/guide` in the FightingEngine folder) before guessing.
- Copy the original game's logic; behavior matters more than exact animation. Every step must also be possible by hand.
- Never edit a built project by hand; change the source and build again.
- **Don't change:** `KNOWLEDGE.md`, `07_test/`, `05_generate/tools/` apart from the files named under "Yours", and other fighters' folders. Needed there? Write it into the hand-back note.

## Hand back
1. Commit small steps on the branch. Send finished pieces with `.\pipeline submit changes "<title>"` (first the list, with `--send` the pull request). Never push past that check.
2. Write `HANDBACK.md` in the folder named under "Yours": what is done, what was tested and how, what is open, what should change in the shared files, new symptoms and their fixes for `KNOWLEDGE.md`.
3. Copy back the private files listed under "Copy back".
On the main computer the branch is merged, everything is rebuilt and the full regression runs there.
