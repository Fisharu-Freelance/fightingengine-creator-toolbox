# FightingEngine Character Creation Pipeline

Take a fighter from a game you own and make him playable in [FightingEngine](https://fightingengine.com/docs/index.html) 0.1.0, with the rules of his own game. By hand or with an AI assistant: every step is a command or a written instruction.

> ### Play it now: [QA 3.2](https://github.com/fisharu/fightingengine-fighters-and-stages/releases/tag/qa-3.2)
> The latest test version: six fighters, a training dummy, seven stages and the Player's Guide. It is a separate download; [all versions](https://github.com/fisharu/fightingengine-fighters-and-stages/releases).
> Moves were checked in a simulator, not yet by many hands. [Tell us what you find](CONTRIBUTING.md).

## In QA 3.2
| Fighter | From | Special |
|---|---|---|
| Paul | Tekken 8 | the baseline: strings, stances, Heat, Rage Art, tornado, wall splats, low parry |
| Alice | Bloody Roar Extreme | changes into her beast form, Hyper Beast, light and heavy guard |
| Terry | KOF: Maximum Impact | special and super moves with their own gauge |
| Donald | a MUGEN character | from 2D sprites to a 3D body, projectiles |
| Zaki, Powered Akira | Project Justice | air throws, supers with bars, attacks out of guard, Zaki's chain |

Stages: School Roof (breakable fence, ring-out), Neon Alley, Freight Train, Temple Court, Moon Flowers, Dojo (breaking walls), Test Cage.

New in 3.2: air throws hold the opponent and can be broken. New since 3.0: one throw break for every fighter, the same sidestep keys for everybody, a new Player's Guide.

## What the pipeline does
**Bring in a fighter**
- One command, `.\pipeline`, that knows all steps, checks the programs you need, shows what is done and what comes next
- Readers for the files of Tekken 8, Bloody Roar Extreme, KOF: Maximum Impact, Project Justice, MUGEN, Street Fighter EX2 Plus and Fighter Maker; a first one for Virtua Fighter 4 Evolution. How far each goes: [code map](_shared/code_map.md)
- Models, skeletons, textures, animations and sounds in one common form; Blender builds the clean model without opening its window
- A move table you edit like a spreadsheet; mistakes are named by line
- Pictures of borrowed motions and portraits without the editor

**Rebuild the game's rules**
- Launchers, juggles, wall hits, damage scaling, counter hits, clean hits, armour, parries, stances, charged moves, tracking, input buffer
- Gauges, supers, transformations, projectiles, attacks out of guard, own throws, chain weapons and things held in the hand
- What was learnt for one game can be used in the next: [catalogue of mechanics](_shared/mechanics_catalogue.md)

**Let different games meet**
- Fisharu Fairness System: scales each game's damage so that a normal good combo costs a similar share of health ([how](_shared/fairness/README.md))
- [One throw break](_shared/throw_breaks.md), [common keys](_shared/controls.md) and [common rules](_shared/cross_game_rules.md); everything else stays as in the fighter's own game

**Stages and looks**
- Stages from a written design, with walls that break and edges to fall from ([how](_shared/stages.md))
- Your own logo, title picture, fonts, colours and fight bars: `.\pipeline ui` ([how](_shared/ui_customisation.md))

## Testing
Most faults are found before a person has to play. All of this runs on your PC with FightingEngine's own match checker.

| Tool | What it answers |
|---|---|
| **Simulator** `07_test/tools/simulate.py` | What happens, frame by frame, when these inputs are played? Two fighters, any distance, walls included |
| **Regression** `07_test/tools/regression.py` | Did an edit change something it shouldn't have? 819 stored results: moves, throws and breaks, guards, floor options, walls, crushes. Shows only what changed |
| **Own test lists** `characters/<name>/tests.txt` | One line per test, in plain input notation; the regression picks them up by itself |
| **Combo finder** `07_test/tools/find_combo.py` | Does the combo from a guide connect here? If not, which step drops? |
| **Pairings** `07_test/tools/pairings.py` | Every fighter against every other: do jab, mid, low and throw work on every body? |
| **Fairness check** `.\pipeline fairness check <a> <b>` | How much do the best routes of two fighters really hurt? |
| **Clean hits** `07_test/tools/measure_clean_hits.py` | At what distance does a move count as a clean hit? |
| **Build check** | Every build is linted: missing states, overlapping frames, routes to nowhere. It should end with `errors: 0` |
| **Checklists** `.\pipeline checklist` | 165 things for a person to try in six fighters, with a short round for little time. Marks are saved at once |
| **Test package** `.\pipeline qa <number>` | One folder for testers: match pack, projects, stages, checklists, guide and checksums. **Check files** tells whether everything arrived |
| **Send results** `.\pipeline submit` | Shows what would be sent; nothing leaves your PC without `--send` |
| **Submission check** | Refuses game files, engine files, keys and personal data, on your PC and again in every pull request |

**It looks after your computer.** `.\pipeline system` measures your PC and sets how many engines run at once. Before a long run it checks memory, disk space and battery and stops if your PC isn't up to it; during the run it waits when memory gets short.

What the tools can't judge: how it looks, sounds and feels. That needs players.

## Where to start
| You want to | Go to |
|---|---|
| Play and report | [QA 3.2](https://github.com/fisharu/fightingengine-fighters-and-stages/releases/tag/qa-3.2), then [CONTRIBUTING.md](CONTRIBUTING.md) |
| Bring in a fighter step by step, without an AI assistant | [_shared/by_hand.md](_shared/by_hand.md); type `.\pipeline` in this folder |
| Start a new character or a new game | [_shared/new_character.md](_shared/new_character.md) |
| Take an open item, alone or with your AI assistant | `.\pipeline items`, [CONTRIBUTE_WITH_CLAUDE.md](CONTRIBUTE_WITH_CLAUDE.md) |
| See what comes next | [_shared/next_steps.md](_shared/next_steps.md) |
| Find out why something doesn't work | [KNOWLEDGE.md](KNOWLEDGE.md), then `games/<game>/` |
| Know which tool does what | [_shared/code_map.md](_shared/code_map.md) |

You need: Windows, FightingEngine 0.1.0, Blender, and your own legal copy of the game. `.\pipeline` tells you what is missing. FightingEngine is looked for in `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0`; set `FE_DIR` if yours is elsewhere.

## How it is built
| # | Folder | Produces |
|---|---|---|
| 0 | `00_intake/` | the character's intake file; for a new game also its game file |
| 1 | `01_extract/` | the game's own files, sorted, with a list |
| 2 | `02_normalize/` | model, textures, sounds, 60 fps clips, readable move data |
| 3 | `03_spec/` | the character spec: one format for every game |
| 4 | `04_blender/` | a clean model on its original skeleton; stages |
| 5 | `05_generate/` | the FightingEngine project |
| 6 | `06_mechanics/` | the game's own systems |
| 7 | `07_test/` | tests, checklists, packages, Player's Guide |

Each folder has a `CONTRACT.md`: inputs, steps, outputs and a check. Documents come in three layers: any game (`KNOWLEDGE.md`, `_shared/`), one game (`games/<game>/`), one character (`characters/<name>/`). A fact goes in the widest layer where it is true.

## What is in this repository, and what isn't
Code, documents, settings and move tables. **No** models, textures, sounds, animations, .blend files, FightingEngine files or decryption keys; `.gitignore` and the submission check keep them out. The playable test package is a separate download with its own notice about rights.

This is an unofficial fan project, not affiliated with FightingEngine or with the owners of the games and characters named here. All names and trademarks belong to their owners.

## License
Original code and documentation: MIT (see [LICENSE](LICENSE)). The license does not cover data or names that come from the games (move names, frame timings and values in `03_spec/`, `06_mechanics/`, `characters/` and `games/`), nor content of the [Wavu wiki](https://wavu.wiki) and other wikis. Those stay with their owners.
