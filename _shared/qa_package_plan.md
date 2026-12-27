# Plan: QA package 1

State: **plan only, nothing below is built** (27 December 2026), except the checklist program. Two parts: the fairness rules become a named, versioned system, and a tester on
another computer gets Paul, Alice and the stages.

## The choice that comes first: what may leave this computer
Both fighters are made of game files: model, textures, sound and animations. So is the TekkenDummy (animations). The project's rule is that these are not shared
(`README.md`, Rights). FightingEngine's license also forbids passing on its installer; every tester installs it from the official website.

| The tester | Gets | Work for the tester |
|---|---|---|
| **A. another person with their own copies of the games** | the QA kit: scripts, move data, stages, checklists. Their computer builds both fighters from their own files | large, once: exports from Tekken 8, reads the Bloody Roar disc |
| **B. another person without the games** | nothing to install: plays on your computer over a remote connection | small, but input lag spoils timing tests |
| **C. you, on a second computer of your own** | the kit plus a finished match pack, copied privately and never uploaded | small |

The kit is the same in A and C, so parts 1 to 3 don't depend on the answer. Only part 4 does.

## 1. Fisharu Fairness System (FFS) 1.0
**Rule:** every fighter keeps its own game's combo scaling. One factor per game makes a typical good combo cost the same share of health in every game. Tekken 8 = 1.

What exists: the rule, the calculator (`_shared/tools/damage_fairness.py`), a data file per game. What is missing:
| # | Step | Done when |
|---|---|---|
| 1.1 | Own folder `_shared/fairness/`: the rules with a version number and change list, moved out of `cross_game_rules.md`; the calculator moves there too | one place to read, old links updated |
| 1.2 | **Measure real combos.** All games still use six equal test hits, so Alice's 0.914 is provisional. Take 3 standard combos without gauge per fighter, play them in the simulator, put them in `damage_rules.json` | `reference_is_measured` is true for both games |
| 1.3 | The builds read the factor themselves. Today Alice's is typed into her recipe and Paul's `100/190` into `gen_fe.py` | changing a game's data file and rebuilding is enough |
| 1.4 | Each built project says which FFS version and factor it used | a tester's report can name it |
| 1.5 | `fairness_check.py <fighter> <fighter>`: plays both in the simulator and compares the numbers below | prints pass or fail per line |
| 1.6 | Rebuild both, `regression.py` for Paul, `check_moves.py` for Alice | Paul unchanged, Alice changed only in damage |

Proposed limits for 1.5, to be tuned by play:
| Compared | Limit |
|---|---|
| Damage of the standard combos without gauge, average | within 10% of each other |
| Best combo without gauge | at most 50% of the health bar |
| Best combo with gauge | at most 70% |
| Distance the standard combos carry | no ring-out from the start position |
| Fastest attack, best attack that is safe on block | only reported: these are each game's own character |

If a limit fails: first the reference combos, then the game's factor. Frame data stays as in the original.

## 2. Contents of QA 1
| Item | In the kit | Note |
|---|---|---|
| Paul, Alice, Alice-2 (second costume) | recipes and move data; no game files | the costume takes its own place in the character list |
| TekkenDummy | build step | built from the tester's Tekken files |
| Dojo, TestCage | finished stages | our own models and pictures. TestCage isn't in FightingEngine's `Stages` folder yet |
| Trapped Under Ice | no | comes with FightingEngine |
| Checklists | yes, with `.\pipeline checklist` | marks are saved in `characters/<name>/test_results.json`, the file to send back |
| Start guide for testers | new, one page | install, build or open, change stage and dummy, how to report |

Left out: Alice-voice, the `*-import` projects, Character-01/02, `.bak` files, `Reference Material`.

## 3. Freeze and pack
1. Finish part 1, and take in the fixes from your Paul and Alice tests that should be in QA 1.
2. Branch `qa/1` and tag `qa-1` in the repository. **The repository is public**, so only what `.gitignore` allows goes there.
3. New command `.\pipeline qa`: checks the FightingEngine version (0.1.0), collects the kit into a new folder with a list of files and checksums, and **stops if a game file is in it**
   (looks at file types and compares with the files in `01_extract/raw`).
4. One version line for reports: QA number, commit, FFS version, FightingEngine version.
5. Small addition to the checklists: that line, the tester's name of choice and graphics card. FightingEngine's emulator can fail on weak graphics cards.

## 4. Hand over
**A:** the tester follows the guide, runs `.\pipeline status paul` and `alice`, builds, then compares with our regression results. First we do the whole path once ourselves from an empty
folder. Known hole: Alice's beast form, second costume and sheet settings are described in her recipe, but their raw imports are not in her step list, so a tester would get stuck there.

**B:** no package. You start a match, the tester controls it remotely and fills in the checklist.

**C:** in the editor, **File > Export Match Pack** with Paul, Alice and Alice-2 as fighters and the three stages. Check: starts from its folder, character select, stage select (the screenpack must offer it),
Alice transforms, walls break. We have never exported a pack, so transformation, stage scripts and own sounds in a pack are untested. Copy it with a USB stick or your own network.

## 5. What the tester does
1. Ten-minute check: starts, both fighters load, sound, all stages, one round won.
2. Short rounds of both checklists.
3. Paul against Alice, 10 matches each way: does a win feel earned on both sides? This is the test of FFS.
4. Sends back `test_results.json` of both fighters and the version line. Results go into each fighter's `edit_list.md`; the next package is QA 2.

## Order
1.1 to 1.6 -> your own tests and fixes -> 3 -> trial from an empty folder (A) or export test (C) -> hand over.
