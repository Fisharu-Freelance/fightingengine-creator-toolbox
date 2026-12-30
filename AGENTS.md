# Map for agents

This repository is **FightingEngine Creator Toolbox**. Public work follows `dev` → `qa` → `main`: start new work on `dev`, promote release candidates to `qa`, and merge only tested candidates into `main`. See `WORKFLOW.md` and `_shared/project_status.md` before changing project-wide process or release documentation.

Goal: build a reliable Creator Toolbox so anyone with their own assets or game's files can implement ideas in FightingEngine easily, by hand or with AI. The roster is primarily a functional test suite and plug-and-play reference set for finding gaps and proving accurate, fast character imports. `README.md` has the stages and the layers.

## What to load
| Task | Load | Leave out |
|---|---|---|
| New game or character | `_shared/new_character.md`, the contract of the current stage, `games/<game>/game.md` | other games and characters |
| New stage | `_shared/stages.md` | characters and games |
| Damage between games, fairness settings | `_shared/fairness/README.md` | character files |
| Fireballs, tatsus, dragon punches, supers, command inputs | `_shared/2d_style_moves.md` | |
| Jump-ins against fighters without an anti-air | `_shared/anti_air.md` | character files |
| A fighting game term (frame trap, spacing trap, combo ...) | `_shared/terms.md`, then the glossary it links | |
| Title screen, fonts, logos, menus, fight UI, portraits | `_shared/ui_customisation.md` | character files |
| Which game or fighter to import next | `games/CANDIDATES.md`, `characters/donald/plan.md` | |
| Somebody wants to help with an open item | `CONTRIBUTE_WITH_CLAUDE.md`, then `python pipeline.py items <id>` | everything the item does not name |
| Give work to a second computer or account | `_shared/handoff/` | |
| Fighters of different games in one match, breakable walls | `_shared/cross_game_rules.md` | character files |
| Throw breaks (one rule for all); keys and the original layouts | `_shared/throw_breaks.md`, `_shared/controls.md` | - |
| What comes next, in order | `_shared/next_steps.md` | `_shared/open_items.json` |
| Use a mechanic in another game or fighter | `_shared/mechanics_catalogue.md`, then only the tool it names | |
| Fix or edit a character | `characters/<name>/edit_list.md`, `KNOWLEDGE.md`, `games/<game>/knowledge.md` | stages 0-4 |
| Game rules (combo, meter, throws) | `games/<game>/system_mechanics.md`, `06_mechanics/CONTRACT.md` | asset and format parts |
| Change a tool | `_shared/code_map.md`, the tool's own docstring | |

`python pipeline.py status <name>` shows the state of a character and the next step (guide for people: `_shared/by_hand.md`).
Every step must stay possible by hand: a new step needs a command or written instructions, and a row in the steps file.

## Where to write
- True for any game: `KNOWLEDGE.md`. True for one game: `games/<game>/`. One fighter's status and open requests: `characters/<name>/edit_list.md`;
  finished ones, word for word: `requests_history.md` there (history only, don't load it to work).
- Never put a game's name, notation or format into a stage contract or `_shared/`, except as a named example.

## Defaults for every character (user)
- **Copy the game's logic**: inputs, windows, cancels, states, reactions, meters. Deviate only where FightingEngine cannot support it, and write the exception with its
  reason into `characters/<name>/README.md`. Research the rules first (`games/<game>/system_mechanics.md`: numbers and sources).
- **Order of trust:** the game's data, then online sources for gaps. For the engine: its manual before trying things out.
- **Behaviour matters more than exact animation.**
- **Native controls and feel.** Keep the original game's buttons and guard; change only what the engine forces. A new button is fine if a mechanic needs it.
  Every added button and every difference goes into `characters/<name>/README.md`.
- **A character who transforms is one character** with several forms, never two fighters.
- **All costumes**, if the game's files have them. Doubtful looks (an outline, for example) get a switch.
- **Combos** must not easily carry to a ring-out from round start, but an extension must stay possible.
How the engine does each: `_shared/new_character.md`, "Controls, forms and costumes".

## Working rules
- The user tests by hand in the **editor**, not the main game. A result from the simulator is "works in the simulator", never "confirmed".
- Generated projects (`Projects\Paul`, `Projects\TekkenDummy`) are deleted on every rebuild: change the sources, not the project.
- After a change: rebuild (0 lint errors), `07_test/tools/regression.py`, review every changed line, `--accept`, then the symptom row and the edit list.
- First session on a PC: `python pipeline.py system --measure`, then test by the plan it prints. Don't rebuild and don't run other simulations while the regression runs.
- User-supplied game files may be inspected, extracted, or decrypted locally when the user has the required access. Never commit game assets, engine files, decryption keys, credentials, or `.blend` files to the public repository (`.gitignore`). The working folder is not a git clone: copy changed files to one to push.
- The game files exist only here and in the backup. After every push `.\pipeline backup`; a clone with the hook (`pipeline backup --hook <clone>`) does it by itself, so set the hook in a new clone.
