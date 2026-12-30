# Contributing to FightingEngine Creator Toolbox

This repository is public so people can test the Creator Toolbox, report gaps, improve Game Blueprints, and contribute safe changes. The roster is a functional test suite and plug-and-play reference set; the main product is the workflow and tools. Read [`WORKFLOW.md`](WORKFLOW.md) for the `dev` → `qa` → `main` promotion path.

## Choose the right contribution

- **Manual QA result:** use the `Manual QA result` issue form. Include the commit or QA package, environment, exact test scope, and pass/fail/blocked result.
- **Bug:** use the `Bug report` issue form. Include exact reproduction steps and evidence.
- **Game Blueprint gap:** open an issue describing the game, rule, source, and missing implementation mapping before adding a guess.
- **Documentation or tool change:** make a small pull request for one subject.

Do not upload game files, extracted assets, engine files, generated projects, credentials, or personal data. Public pull requests remain visible after they close.

## Public tester workflow

1. Fork `Fisharu-Freelance/fightingengine-creator-toolbox`, or clone it if you only need to test.
2. Download the current QA package when testing the roster. Use the package's `START_HERE.html`.
3. For the no-assets/no-AI workflow, start with `README.md`, `_shared/by_hand.md`, and `_shared/fresh_user_no_assets_test.md` only.
4. Record the exact commit/package version and environment.
5. Submit manual results through the issue form. Do not claim editor success from simulator output.

## Contributor workflow

```text
git clone https://github.com/Fisharu-Freelance/fightingengine-creator-toolbox.git
git checkout dev
git checkout -b docs/short-description
# edit one subject
git diff --check
python 07_test/tools/test_check_submission.py
python 07_test/tools/test_regression_smoke.py
git add <explicit-files>
git commit -m "docs: describe <subject>"
git push -u origin HEAD
```

Open a pull request against `dev` for normal work. Maintainers promote a coherent, tested slice from `dev` to `qa`, then from `qa` to `main`. The PR must state:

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
- Keep release candidates isolated on `qa`; do not mix new feature work into a candidate under test.
- Record unresolved behavior in `KNOWLEDGE.md`, the relevant Game Blueprint, or the character `edit_list.md`; never fill a gap with an unsupported guess.

## Organization access

The project can be administered through the `Fisharu-Freelance` GitHub organization. Give people the lowest access they need:

- public testers: no repository write access; issues and pull requests are enough;
- recurring contributors: organization member or repository collaborator with `write` only after they have a clear contribution role;
- maintainers: organization `maintain` or `admin` only for people managing releases/settings.

Invitations and access changes are made by the organization owner, not by a pull request. Re-check membership and repository permissions after every change.
