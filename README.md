# FightingEngine Character Creation Pipeline

**Goal:** a person who owns a game puts the data of one of its fighters into this pipeline and gets a fighter that plays inside
[FightingEngine](https://fightingengine.com/docs/index.html) (0.1.0), adjusted to that engine's rules. It is built to take characters from different games.

In the engine: Paul (Tekken 8), Alice (Bloody Roar Extreme), Terry (KOF: Maximum Impact), Donald (MUGEN), Zaki and Powered Akira (Project Justice), and five own stages (`_shared/stages.md`). Next: Skullomania (Fighter Maker, PlayStation). What a new character needs is in
`_shared/new_character.md`; how much of the code is still tied to Tekken is in `_shared/code_map.md`.

## Where to start
| You want to | Read |
|---|---|
| Do it yourself, step by step, without an AI assistant | `_shared/by_hand.md`; type `.\pipeline` in this folder |
| Bring in a new character or a new game | `_shared/new_character.md` |
| Work on Paul | `characters/paul/edit_list.md`, then `KNOWLEDGE.md` and `games/tekken8/` |
| Debug something | `KNOWLEDGE.md` (engine), then `games/<game>/knowledge.md` |
| Find out how to test on your PC | `.\pipeline system --measure` |
| Know which tool does what | `_shared/code_map.md` |

**Want to help with Claude?** [CONTRIBUTE_WITH_CLAUDE.md](CONTRIBUTE_WITH_CLAUDE.md): pick an open item, let it work, send a pull request.

## Stages
Run one at a time. Each folder has a `CONTRACT.md` with inputs, steps, outputs and a check. Don't start a stage before the check of the
one before has passed.

| # | Folder | Produces |
|---|---|---|
| 0 | `00_intake/` | The character's intake file; for a new game also its game file |
| 1 | `01_extract/` | The game's own files, sorted, with a list |
| 2 | `02_normalize/` | Model, PNG textures, 16-bit WAV, 60 fps clips, readable move data |
| 3 | `03_spec/` | The character spec: one format for every game |
| 4 | `04_blender/` | A clean model on its original skeleton, exported with the FightingEngine add-on |
| 5 | `05_generate/` | The FightingEngine project |
| 6 | `06_mechanics/` | The game's own systems (meters, combo rules, throws ...) |
| 7 | `07_test/` | Test results |

The game matters most in stages 1-3 and 6. From the spec on, the format is the same for every game.

## Three layers of documents
| Layer | Folder | Holds |
|---|---|---|
| Any game | `KNOWLEDGE.md`, `_shared/`, the stage contracts | FightingEngine facts, formats, method |
| One game | `games/<game>/` | Where its data is, formats, tools, facts, fighting rules |
| One character | `characters/<name>/` | Sources chosen, edit list, open items |

A fact goes in the widest layer where it is true. Start a new game or character from the `_template` folders.

## What this repository contains
Pipeline code, contracts, documents, and Paul's spec and mechanics data. It does **not** contain game assets (models, textures, audio,
animation data, .blend files), FightingEngine files or third-party tools; `.gitignore` keeps them out. You need your own legal copy of the
game and the tools named in its game file. Scripts find the pipeline folder from their own location and FightingEngine at
`%LOCALAPPDATA%\Programs\FightingEngine\0.1.0`; set `FE_DIR` (and, for Paul, `PAUL_IMPORT_PROJECT`) if yours differ.

Frame data and move names in `03_spec/` come from the Wavu wiki (https://wavu.wiki) and the game's own move data. TEKKEN is a trademark of
Bandai Namco Entertainment; this project is unofficial and not affiliated with it.

## License
Original code and documentation: MIT (see `LICENSE`). The license does not cover game data or names derived from TEKKEN 8 (move names, frame
timings in `03_spec/`), nor Wavu wiki content, which stay with their owners.
