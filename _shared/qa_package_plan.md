# QA packages

A QA package is one folder for a tester on another computer: match pack, editor projects, stages, checklists, guide, checksums.

    .\pipeline qa 1            makes QA packages/QA-1 (about 10 minutes)

What goes in: `FIGHTERS` and `STAGES` at the top of `07_test/tools/make_match_pack.py`, `CHECKLISTS` in `07_test/tools/qa_package.py`. The guide is `07_test/qa/START_HERE.html`; bring its
"Already known" list up to date for each package. The folder is not part of the repository. FightingEngine itself is not in it: its license lets everybody install their own copy only.

## QA 1 (27 December 2026)
| Item | Included |
|---|---|
| Paul, Alice, Alice 2 (second costume), Tekken Dummy | in the match pack and as projects |
| Dojo, Test Cage | in the match pack and as stages; Trapped Under Ice in the match pack |
| Checklists of Paul and Alice | without earlier marks. Alice's part 7 is for a player who knows the original |
| Bloody Roar dummy | no, still to be built (template: the game's default player 1 character) |

Testers: the user on a second computer, and the Alice player.

## Making the next one
1. Take in fixes, rebuild, lint 0 errors, `regression.py`, `.\pipeline fairness check paul alice`.
2. Update the "Already known" list in the guide. `.\pipeline qa 2`.
3. Push, and set the tag `qa-2` on that commit.
4. On the other computer: copy the folder, double-click "Check files", then follow "START HERE".

## When results come back
`Checklists/characters/<name>/test_results.json`, its `_version` line names the package. Fails and notes go into the fighter's `edit_list.md` in the tester's words. Marks from the user's own computer:
`characters/<name>/test_results.json`.
