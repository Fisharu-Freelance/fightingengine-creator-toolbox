# Map for agents

Goal: turn a fighter from any game the user owns into a FightingEngine character. `README.md` has the stages and the layers.

## What to load
| Task | Load | Leave out |
|---|---|---|
| New game or character | `_shared/new_character.md`, the contract of the current stage, `games/<game>/game.md` | other games and characters |
| Fix or edit a character | `characters/<name>/edit_list.md`, `KNOWLEDGE.md`, `games/<game>/knowledge.md` | stages 0-4 |
| Game rules (combo, meter, throws) | `games/<game>/system_mechanics.md`, `06_mechanics/CONTRACT.md` | asset and format parts |
| Change a tool | `_shared/code_map.md`, the tool's own docstring | |

`python pipeline.py status <name>` shows the state of a character and the next step (guide for people: `_shared/by_hand.md`).
Every step must stay possible by hand: a new step needs a command or written instructions, and a row in the steps file.

## Where to write
- True for any game: `KNOWLEDGE.md`. True for one game: `games/<game>/`. One fighter's status and the user's requests: `characters/<name>/`.
- Never put a game's name, notation or format into a stage contract or `_shared/`, except as a named example.

## Working rules
- The user tests by hand in the **editor**, not the main game. A result from the simulator is "works in the simulator", never "confirmed".
- Generated projects (`Projects\Paul`, `Projects\TekkenDummy`) are deleted on every rebuild: change the sources, not the project.
- After a change: rebuild (0 lint errors), `07_test/tools/regression.py`, review every changed line, `--save`, then the symptom row and the edit list.
- Don't rebuild and don't run other simulations while the regression runs.
- No game assets, keys or decryption; `.gitignore` lists what stays local. The working folder is not a git clone: copy changed files to one to push.
