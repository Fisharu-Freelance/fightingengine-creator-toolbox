# Central status and ticket audit

## Follow-up — Tekken 8 mechanics handoff

The next focused session is tracked as CT-018. Start with
[`tekken8_system_mechanics_handoff.md`](tekken8_system_mechanics_handoff.md)
and `games/tekken8/system_mechanics.md`. The latter is historical, Paul-oriented
working material, not a complete Wavu Mechanics conversion. No requested Chrome
Single page archive was completed. Preserve the existing dirty Paul/Tekken
changes; the handoff records their paths, known test/build limitations, scope,
and evidence boundaries. No new code tests were run for this documentation
handoff.

30 December 2026 | Repository snapshot `d9fe723`

After reading `AGENTS.md`, I reviewed only `_shared/project_status.md` and
`_shared/TICKETS.md` as documentation. I compared claims with Git history,
source, tracked data, saved results and focused Python tests. I did not
recheck linked documents, historical CI logs or private evidence.

## Findings

- Git records PR #5 at `8e80c6d`. The QA4 test counts and GitHub checks
  describe that candidate. Earlier DONE entries retain their historical counts.
- Commit `85ac8f8` removed completed rows. CT-014 through CT-016 correspond
  to DONE-020 through DONE-022. CH-027 was already marked DONE in `3314dda`.
  That research entry alone cannot establish a working VF4 import.
- Wolf, Aoi and Lei-Fei have local moves and recipes from `4c54e76`,
  `d6c9f0b` and `6f72f74`. CT-017 still needs verified MRG decoding,
  weighted models, skeletons, clips, move data and editor validation.
- All 13 games in `games/blueprints.json` have route JSON. The five unknown
  routes have empty steps and stop conditions. Four other cards are partial
  and four are verified. Card coverage alone leaves CT-006 open.
- CT-005 has 819 saved lines in `07_test/baseline.txt` from `97c1c63`.
  Calling `regression.suites()` stopped in `hard_dojo()` with FileNotFoundError
  for `07_test/stages/Dojo/stage.json`. No full regression ran in this audit.
  Memory use and the current full result count remain unverified.

## Focused checks

Python 3.14.9 passed 17 tests across five files. Counts are unittest methods.

| Test file | Passed | Scope |
|---|---:|---|
| `_shared/prototyper/test_check_picks.py` | 7 | Pick and handoff validation |
| `characters/jessica/test_provenance.py` | 3 | Ledger checks including 21 missing records |
| `07_test/tools/test_check_ct007.py` | 5 | Checklist validator behavior |
| `07_test/tools/test_fairness_mirrors.py` | 1 | Consistency of 15 recorded cases from `74ff3e0`, without replay |
| `07_test/tools/test_ui_theme.py` | 1 | Six logo settings subcases in one method (DONE-035) |

## Open gates

The tracker uses BLOCKED when the next step depends on external evidence.
No human gate was closed.

- CT-002 and CT-013 still need all 17 records from a clean Windows environment,
  fresh legally owned sources for a new game, onboarding through generation,
  safety checks, deletion and rebuild, provenance and editor evidence.
- CT-003 and CT-004 need hands-on drill and behavior checks. CT-007 needs
  saved editor observations and an authoritative resolution of Paul's duplicate
  O9. The AA1 display fix in `f7cbb98` only addresses rendering.
- CT-009 and CT-010 need reviewed source and rights evidence for nine motion
  and twelve audio slots. Jessica's playable build and fresh-copy test also
  remain open. CT-011 still needs finished theme assets and license evidence.
- Fighter, combo, stage and UI behavior still require editor observations.
  Simulator reports and offline checks cannot establish those outcomes.
