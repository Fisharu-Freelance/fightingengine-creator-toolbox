# Contributing to FightingEngine Creator Toolbox

This repository is public so people can test the Creator Toolbox, report gaps, improve Game Blueprints, and contribute safe changes. The roster is a functional test suite and plug-and-play reference set; the main product is the workflow and tools. Read [`WORKFLOW.md`](WORKFLOW.md) for the `dev` → `testers` → `main` promotion path. Contributors open pull requests into `testers`.

## Choose the right contribution

- **Manual QA result:** use the `Manual QA result` issue form. Include the commit or QA package, environment, exact test scope, and pass/fail/blocked result.
- **Bug:** use the `Bug report` issue form. Include exact reproduction steps and evidence.
- **Game Blueprint gap:** open an issue describing the game, rule, source, and missing implementation mapping before adding a guess.
- **Game Blueprint contribution:** start with the [Game Blueprint Shortlist](games/BLUEPRINT_SHORTLIST.md) to choose a candidate, then follow the [Game Blueprint contract and review gate](_shared/game_blueprints.md). The shortlist is a candidate/status aid; it is not itself a finished Blueprint or a substitute for source and test evidence.
- **Documentation or tool change:** make a small pull request for one subject.

Do not upload game files, extracted assets, engine files, generated projects, credentials, or personal data. Public pull requests remain visible after they close.

## Public tester workflow

1. Fork `Fisharu-Freelance/fightingengine-creator-toolbox`, or clone it if you only need to test.
2. For release-candidate acceptance, start with `_shared/qa4_fresh_install_runbook.md` and `_shared/qa4_creator_toolbox_import.md`.
3. Record the exact commit and environment.
4. Submit manual results through the issue form. Do not claim editor success from simulator output.

## Contributor workflow

```text
# fork the repository on GitHub first, then clone your fork
git clone https://github.com/<your-account>/fightingengine-creator-toolbox.git
cd fightingengine-creator-toolbox
git checkout testers
git checkout -b docs/short-description
# edit one subject
git diff --check
python 07_test/tools/test_check_submission.py
python 07_test/tools/test_regression_smoke.py
git add <explicit-files>
git commit -m "docs: describe <subject>"
git push -u origin HEAD
```

Open a pull request from your fork against `testers`. You do not need to be a member of the organization. The owner promotes a coherent, tested slice from `testers` to `main`. The PR must state:

- what changed and why;
- what was tested and whether it was simulator-only, editor-tested, or documentation-only;
- which Game Blueprint, character, or Creator Toolbox workflow it affects;
- whether any manual testing remains;
- that no prohibited assets or private data are included.

Contributors do not push directly to `main`. Maintainers review the diff, check the automated checks, confirm the file-safety check, and merge only after the evidence is sufficient.

## Maintainer workflow

- Triage issues with `bug`, `qa`, `blueprint`, `creator-toolbox`, and `needs-triage` labels.
- Move accepted work into a small issue with a clear acceptance condition.
- Ask contributors to use branches and pull requests; do not merge unrelated subjects together.
- Run the editor/manual checks on the maintainer's machine for anything that changes behavior, visuals, sounds, controls, or stages.
- Keep `main` releasable. Heavy engine regression and editor QA stay outside GitHub Actions unless a runner can verify them honestly.
- Promote `testers` to `main` by pull request; do not mix new feature work into a candidate under test.
- Record unresolved behavior in `KNOWLEDGE.md`, the relevant Game Blueprint, or the character `edit_list.md`; never fill a gap with an unsupported guess.

## Organization access

The project can be administered through the `Fisharu-Freelance` GitHub organization. Give people the lowest access they need:

- public testers: no repository write access; issues and pull requests are enough;
- recurring contributors: organization member or repository collaborator with `write` only after they have a clear contribution role;
- maintainers: organization `maintain` or `admin` only for people managing releases/settings.

Invitations and access changes are made by the organization owner, not by a pull request. Re-check membership and repository permissions after every change.
