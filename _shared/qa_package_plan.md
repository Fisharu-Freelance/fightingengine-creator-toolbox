# Plan: QA package 1

State on 27 December 2026: part 1 is built (factor provisional), the checklist program too, and a trial export worked. The rest is a plan. Two parts: the fairness rules become a named, versioned system, and a tester on
another computer gets Paul, Alice and the stages.

## Decided
- **The tester is the user, on a second computer of their own.** So they get a finished match pack, copied privately. Nothing has to be built there.
- Fighters and dummies are made of game files, so the pack is never uploaded or passed on (`README.md`, Rights). The public repository gets code and documents only.
- FightingEngine 0.1.0 is installed there from the official website: its license forbids passing on the installer.
- The training dummies are included.

## 1. Fisharu Fairness System (FFS) 1.0
**Rule:** every fighter keeps its own game's combo scaling. One factor per game makes a typical good combo cost the same share of health in every game. Tekken 8 = 1.

**Built:** `_shared/fairness/README.md`: rules, version, settings, automatic factor, stamp in every project, check. Left: the real combos of an Alice player, and limits tuned by play.

If a limit fails: first the reference combos, then the game's factor. Frame data stays as in the original.

## 2. Contents of QA 1
| Item | Included | Note |
|---|---|---|
| Paul, Alice, Alice-2 (second costume) | yes | the costume takes its own place in the character list |
| Tekken Dummy | yes, as a fighter you can choose | Tekken's rules on FightMan's body. As a project too, so the editor can use it as the opponent |
| Bloody Roar dummy | yes, **still to be built** | `make_dummy.py` copies a built fighter. The template is the game's default player 1 character, who first has to be brought in with a small move table |
| Dojo, TestCage | finished stages | our own models and pictures. TestCage isn't in FightingEngine's `Stages` folder yet |
| Trapped Under Ice | yes | comes with FightingEngine; third stage of the pack |
| Checklists | yes, with `.\pipeline checklist` | marks are saved in `characters/<name>/test_results.json`, the file to send back |
| Start guide for testers | new, one page | install, open the pack, choose stage and dummy, how to report |

The dummy settings (guard, getting up, F7) belong to the editor. So the folder also holds the projects Paul, Alice, Alice-2 and the dummies, for tests that need them.

Left out: Alice-voice, the `*-import` projects, Character-01/02, `.bak` files, `Reference Material`.

## 3. Freeze and pack
1. Finish part 1, and take in the fixes from your Paul and Alice tests that should be in QA 1.
2. Branch `qa/1` and tag `qa-1` in the repository. **The repository is public**, so only what `.gitignore` allows goes there.
3. New command `.\pipeline qa`: checks the FightingEngine version, exports the match pack (`07_test/tools/make_match_pack.py`) and adds projects, checklists, guide and a list of checksums.
4. One version line for reports: QA number, commit, FFS version, FightingEngine version.
5. Small addition to the checklists: that line, the tester's name of choice and graphics card. FightingEngine's emulator can fail on weak graphics cards.

## 4. Hand over
1. Copy the folder with a USB stick or your own network.
2. Second computer: install FightingEngine 0.1.0, then **File > Play Match Pack** and choose `roster.json`. For the dummy settings open a project with Ctrl+O instead.
3. Trial export: Paul, Alice, Alice 2 and Tekken Dummy with Dojo, Test Cage and Trapped Under Ice became one pack of 904 MB in 6 minutes, and the engine's checks of four matches passed. Nobody has opened it by hand yet: character select, transformation, breaking walls and sound

## 5. What the tester does
1. Ten-minute check: starts, both fighters load, sound, all stages, one round won.
2. Short rounds of both checklists.
3. Paul against Alice, 10 matches each way: does a win feel earned on both sides? This is the test of FFS.
4. Sends back `test_results.json` of both fighters and the version line. Results go into each fighter's `edit_list.md`; the next package is QA 2.

## Order
Alice player's combos -> launch height of Paul (his advanced combo) -> Bloody Roar dummy -> your own tests and fixes -> 3 -> copy to the second computer.
