# Map for agents

This repository is **FightingEngine Creator Toolbox**. Public work goes to `testers` by pull request from a fork; `main` takes changes only by pull request with the owner's approval. See `WORKFLOW.md` and `_shared/project_status.md` before changing project-wide process or release documentation.

Goal: build a reliable Creator Toolbox so anyone with their own assets or game's files can implement ideas in FightingEngine easily, by hand or with AI. The roster is primarily a functional test suite and plug-and-play reference set for finding gaps and proving accurate, fast character imports. `README.md` maps the stage folders.

## Context rules (every model, every subagent)
1. **Load only what the map below names.** Search first (`git grep`, `rg`), then read the lines you need. Don't read a file over 600 lines from start to end.
2. **Keep command output short.** Send long test, build and regression output to a log file and read its last lines. Report the counts and the failures, not the whole log.
3. **Delegate only when told to.** Use a subagent when the user asks for one, or when your task prompt says which parts to hand out. Give it the exact files and the check to run.
4. **Match effort to the task.** Routine edits and lookups need little reasoning. Missing context is fixed by finding the right file, not by thinking longer.
5. **Keep state in files, not in the chat.** Progress and open items go where "Where to write" says. A new session starts from those files and `python pipeline.py status <name>`.
6. **Verify before stopping.** After a change to a `.py` file run the check that covers it, and report the result. If you cannot run it, say why.
7. **One item at a time**, by the simplest route that works.

`07_test/tools/test_context_budget.py` keeps these files small. If it fails, move detail into a file that is loaded only when needed; don't raise the limit.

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
| Which game or fighter to import next | `games/CANDIDATES.md` | |
| Somebody wants to help with an open item | `CONTRIBUTE_WITH_CLAUDE.md`, then `python pipeline.py items <id>` | everything the item does not name |
| Fighters of different games in one match, breakable walls | `_shared/cross_game_rules.md` | character files |
| Throw breaks (one rule for all); keys and the original layouts | `_shared/throw_breaks.md`, `_shared/controls.md` | - |
| What comes next, in order | `_shared/next_steps.md` | `_shared/open_items.json` |
| Use a mechanic in another game or fighter | `_shared/mechanics_catalogue.md`, then only the tool it names | |
| Fix or edit a character | `characters/<name>/edit_list.md`, `games/<game>/knowledge.md`, `KNOWLEDGE.md` (an index: open only the file it names) | stages 0-4 |
| Game rules (combo, meter, throws) | `games/<game>/system_mechanics.md`, `06_mechanics/CONTRACT.md` | asset and format parts |
| Change a tool | `_shared/code_map.md`, the tool's own docstring | |

`python pipeline.py status <name>` shows the state of a character and the next step (guide for people: `_shared/by_hand.md`).
Every step must stay possible by hand: a new step needs a command or written instructions, and a row in the steps file.

## Where to write
- True for any game: the file `KNOWLEDGE.md` names. True for one game: `games/<game>/`. One fighter's status and open requests: `characters/<name>/edit_list.md`;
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
- First session on a PC with Paul built and tests idle: `python pipeline.py system --measure`, then test by the plan it prints. Don't rebuild and don't run other simulations while the regression runs.
- User-supplied game files may be inspected, extracted, or decrypted locally when the user has the required access. Never commit game assets, engine files, decryption keys, credentials, or `.blend` files to the public repository (`.gitignore`). If working outside a Git clone, copy only reviewed public changes into a clone to push.
- The game files exist only here and in the backup. After every push `.\pipeline backup`; set `.\pipeline backup --hook <clone>` in a new clone. It attempts backup before pushing. Check the result because failure does not stop the push.
