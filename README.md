# FightingEngine Character Creation Pipeline

Take a fighter from a game you own and make him playable in [FightingEngine](https://fightingengine.com/docs/index.html) 0.1.0, with the rules of his own game. By hand or with an AI assistant: every step is a command or a written instruction.

## Current project focus: The Creator Toolbox

This project is primarily a reliable set of tools that lets other people implement their own assets and ideas in FightingEngine easily. The character roster exists primarily as a test suite: each fighter exposes engine and pipeline gaps, while also serving people who want to plug in a character as accurately and quickly as possible. The **Game Blueprints** in `games/<game>/` are a core part of that toolbox: they must make each game's controls, mechanics, sources, implementation mapping, tests, and unknowns accessible to both humans and agents. The workflow must also work without an AI assistant for people who can copy commands and follow written instructions; `_shared/fresh_user_no_assets_test.md` is the manual acceptance run. Until the practical Creator Toolbox priorities are finished, work on unrelated fighter additions, research, polish, and experiments is deferred. The active priority list is in [_shared/next_steps.md](_shared/next_steps.md); the key work is the fresh-PC workflow, complete Game Blueprints, Training Dummy, editor checklists, the move-picker prototype, reusable legal assets, and UI customization.

**[Check out the QA Branch](../../tree/qa/latest) for the latest fixes and features in development!**

## What is in it (version 3.2)
Moves were checked in a simulator, not yet by many hands. [Tell us what you find](CONTRIBUTING.md).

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
| **Submission check** | Refuses game files, engine files, credentials and personal data, on your PC and again in every pull request |

Run `.\pipeline system` for a hardware report and suggested engine count. Timing with `--measure` requires a built Paul and saves local settings.

What the tools can't judge: how it looks, sounds and feels. That needs players.

## Where to start
| You want to | Go to |
|---|---|
| Test and report | the [QA Branch](../../tree/qa/latest), then [CONTRIBUTING.md](CONTRIBUTING.md) |
| Rebuild one of our fighters from your own game | [Remake the fighters from scratch](#remake-the-fighters-from-scratch) |
| Bring in a fighter step by step, without an AI assistant | [_shared/by_hand.md](_shared/by_hand.md); type `.\pipeline` in this folder |
| Start a new character or a new game | [_shared/new_character.md](_shared/new_character.md) |
| Take an open item, alone or with your AI assistant | `.\pipeline items`, [CONTRIBUTE_WITH_CLAUDE.md](CONTRIBUTE_WITH_CLAUDE.md) |
| See what comes next | [_shared/next_steps.md](_shared/next_steps.md) |
| Find out why something doesn't work | [KNOWLEDGE.md](KNOWLEDGE.md), then `games/<game>/` |
| Know which tool does what | [_shared/code_map.md](_shared/code_map.md) |

## Try it without any game
Start with the [no-assets run sheet](_shared/fresh_user_no_assets_test.md). Use Windows PowerShell in the repository root and FightingEngine 0.1.0 with its bundled Python and Characters/FightMan sample. No Blender or game export is needed for this route.

```powershell
.\pipeline
.\pipeline fresh-check
.\pipeline system
.\pipeline dummy
```

Stop on missing setup files. The builder replaces a marked TrainingDummy under the engine's Projects folder. Look for `errors: 0`, then follow the run sheet for the simulator command, eleven editor drills and checklist save test. FightingEngine's sample remains subject to [its license](https://fightingengine.com).

## Remake the fighters from scratch
The repository holds the tools, settings and move tables, but no game files or access credentials. With your own copy of a game, and any access material you are authorized to use kept locally, you make the missing files again. Nobody here gives out games or disc images.

### 1. Programs
| Program | For | Needed by |
|---|---|---|
| Windows and [FightingEngine](https://fightingengine.com) 0.1.0 ([manual](https://fightingengine.com/docs/index.html)) | engine and editor; brings Python with NumPy and Pillow | all |
| [Blender](https://www.blender.org/download/) 4.4 or newer with FightingEngine's add-on "Rig & Reactions" | models and stages | all |
| [FModel](https://fmodel.app), [UEFormat](https://github.com/h4lfheart/UEFormat) add-on for Blender, [vgmstream](https://github.com/vgmstream/vgmstream) | models, textures and sounds out of Unreal games | Paul |
| A 3D modelling program or a generator such as [Meshy](https://www.meshy.ai) | models that no game file gives | Donald, stages |
| [Git](https://git-scm.com), [GitHub CLI](https://cli.github.com) | optional: send changes back | - |

In PowerShell at the repository root, set up the bundled interpreter for the commands below. For a custom install, replace the default path with the folder containing Editor.exe.

```powershell
if (!$env:FE_DIR) { $env:FE_DIR = "$env:LOCALAPPDATA\Programs\FightingEngine\0.1.0" }
$py = "$env:FE_DIR\Runtime\python\python.exe"
.\pipeline
.\pipeline system
```

For Q3, run `.\pipeline items Q3` and save a copy of the chosen fighter's remake.md outside the checkout **before building**. Compare extracted counts to that copy since the build rewrites the page. Record each command and first failure on a separate fresh PC through extraction, Blender, import and build.

### 2. Game files
Put the results where the table says; the settings of each fighter (`recipe.json`) look there. Every fighter also has one page with the exact paths, how many files a complete set has, the settings and the move tables: [Paul](characters/paul/remake.md), [Alice](characters/alice/remake.md), [Terry](characters/terry/remake.md), [Zaki](characters/zaki/remake.md), [Powered Akira](characters/powered_akira/remake.md), [Donald](characters/donald/remake.md). The pipeline writes this page (`remake.md`) after every build, for new fighters too.

| Fighter | Your own copy of | Files used | Result goes to | Instructions |
|---|---|---|---|---|
| **Paul** | [Tekken 8](https://store.steampowered.com/app/1778820/TEKKEN_8/), PC | model, textures and sounds of `grf` from the Unreal archives; his move data (`moveset.motbin`, `.anmbin`, `.stllstb`, `.mvl`) | `Reference Material/Tekken 8/` (model), `01_extract/raw/tekken8/paul/TK8_PAUL/` (moves) | [game](games/tekken8/game.md), [his parts](characters/paul/intake.md). **See the note below** |
| **Alice** | Bloody Roar Extreme, Xbox (tested: European disc) | disc image `.iso`; fighter code `ali` | `01_extract/raw/bloody_roar_extreme/ali/` | [step by step](games/bloody_roar_extreme/EXTRACT.md), [her parts](characters/alice/intake.md) |
| **Terry** | KOF: Maximum Impact, PlayStation 2 (tested: USA disc) | disc image `.iso`; fighter code `te` | `01_extract/raw/kof_maximum_impact/terry/` | [step by step](games/kof_maximum_impact/EXTRACT.md), [his parts](characters/terry/intake.md) |
| **Zaki** | Project Justice, Dreamcast (tested: European disc) | disc image, `(Track 3).bin`; fighter number 22 | `01_extract/raw/project_justice/zaki/` | commands below, [file format](games/project_justice/format.md), [her parts](characters/zaki/intake.md) |
| **Powered Akira** | the same disc | fighter number 16 | `01_extract/raw/project_justice/powered_akira/` | commands below, [her parts](characters/powered_akira/intake.md) |
| **Donald** | the MUGEN character by kishio, version of 18 February 2010 | `.def .cmd .cns .air .sff .snd`: moves, timing, hit boxes, sprites, sounds | `01_extract/raw/mugen/donald/`, `01_extract/raw/donald/` | [reader](games/mugen/format.md), [move plan](characters/donald/plan.md), [brief for the 3D body](characters/donald/model_brief.md) |
| **Training Dummy** | **no game needed** | FightingEngine's own sample fighter | - | `.\pipeline dummy` |
| Tekken Dummy | Tekken 8, PC | Paul's import and exported motions | - | `.\pipeline run paul dummy` |

**Paul:** his move data can't be copied out of the game's folder; a separate tool saves it from the running game, see [game.md](games/tekken8/game.md). The steps `clips`, `throws`, `floor`, `extra`, `round` and `spec` then read it (`tk8motbin.py`). What was read out (moves, frames, cancels) is also here in [character_spec.json](03_spec/character_spec.json) and as a [table](characters/paul/move_data.csv).

**Zaki and Akira** (for Akira: `16` and `powered_akira`), with FightingEngine's Python as `$py`:
```powershell
& $py games/project_justice/tools/pj_extract.py "D:\path\to\(Track 3).bin" 22 01_extract/raw/project_justice/zaki
& $py games/project_justice/tools/pj_sound.py "D:\path\to\(Track 3).bin" 22 01_extract/raw/project_justice/zaki/voice
& $py games/project_justice/tools/pj_table.py zaki
```
Before running the last command, copy the finished moves.csv from the chosen character folder outside the checkout. The command creates clips_moves/ and overwrites moves.csv. Restore your saved table before building.

**Donald:** a MUGEN character is drawn, so the sprites give key poses, timing and boxes but no 3D body. You supply `donald_body.glb`, `skeleton.json` and motions, and the props `apple_bomb.glb`, `giant_fry.glb` and `hamburger.glb`. Ours were modelled for this project and use another game's body and motions as a base; they are not included.

### 3. Build
The same for Alice, Terry, Zaki, Akira and Donald; `<name>` is the folder in `characters/`:
```powershell
.\pipeline status <name>
.\pipeline run <name> model
.\pipeline run <name> rig
.\pipeline run <name> import
.\pipeline run <name> build
.\pipeline run <name> play
```
Close the editor before `import`. `status` tells what is done and what comes next, `show <name> <step>` explains a step. The build should end with `errors: 0`. Then open the project in the editor. All details: [by_hand.md](_shared/by_hand.md).

### 4. Stages, sounds, pictures
- **Stages:** `04_blender/tools/build_stage.py <stage>` builds SchoolRoof, NeonAlley, FreightTrain, TempleCourt and MoonFlowers at once with simple stand-ins. For the full look, make the models with the sizes and prompts from `stage_brief.py` and save them as `07_test/stages/assets/<stage>/<name>.glb`. Some of our pieces came from Project Justice and KOF: Maximum Impact (`pj_stage.py`, `kofmi_stage.py`). [How](_shared/stages.md)
- **Dojo and Test Cage:** made by code, `build_dojo.py` and `build_cage.py`.
- **Zaki's chain, portraits, Player's Guide:** made by `chain_weapon.py`, `portrait.py` and `07_test/players_guide/build_guide.py` from the built fighters.
- **Hits, falls and getting up that a game doesn't have** are borrowed from FightingEngine's own sample fighter; `borrowed.md` in the folders of Alice, Zaki, Akira and Donald lists them.

### Fighters in preparation
| Fighter | Game needed |
|---|---|
| Jessica, an original fighter for everybody: [plan](characters/jessica/plan.md) | none |
| Skullomania | Street Fighter EX2 Plus and Fighter Maker, PlayStation |
| Wolf, Aoi, Lei-Fei | Virtua Fighter 4 Evolution, PlayStation 2 |
| Steve | Tekken 7, PC |
| Hugo | sfIII (Street Fighter III: 3rd Strike) or Street Fighter X Tekken, not decided |
| Paul's red gi | Tekken 3, PlayStation |

### Where the rules and frame data come from
[Wavu wiki](https://wavu.wiki) (Tekken), [Mizuumi wiki](https://mizuumi.wiki/w/Bloody_Roar_Extreme) (Bloody Roar), [SuperCombo wiki](https://wiki.supercombo.gg/w/Project_Justice) (Project Justice), [notes on Rival Schools' files](https://github.com/openkumite/ok_rival_schools_converter), [Fighting Game Glossary](https://glossary.infil.net/) (terms), and the games themselves.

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
Code, documents, settings and move tables. **No** models, textures, sounds, animations, `.blend` files, FightingEngine files, credentials, or decryption material; `.gitignore` and the submission check keep them out. To play a fighter you build it from your own copy of the game and keep any authorized access material local.

This is an unofficial fan project, not affiliated with FightingEngine or with the owners of the games and characters named here. All names and trademarks belong to their owners.

## License
Original code and documentation: MIT (see [LICENSE](LICENSE)). The license does not cover data or names that come from the games (move names, frame timings and values in `03_spec/`, `06_mechanics/`, `characters/` and `games/`), nor content of the [Wavu wiki](https://wavu.wiki) and other wikis. Those stay with their owners.
