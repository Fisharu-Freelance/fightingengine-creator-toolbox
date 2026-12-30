# Development and release workflow

This repository has three long-lived branches. They have different evidence standards and different purposes.

## Branches

| Branch | Purpose | Promotion rule |
|---|---|---|
| `dev` | New implementation, documentation, blueprint, and tool work | Every change starts here. Keep commits focused and use a pull request when practical. |
| `qa` | Release-candidate integration and QA evidence | Promote a coherent, checked slice from `dev`. Do not add unrelated feature work while a candidate is under test. |
| `main` | Public, releasable state | Promote only the tested candidate from `qa`. |

The repository should contain only these three long-lived branches. Short-lived contributor branches are deleted after their pull request is merged.

## Standard promotion path

1. Create a branch from `dev` for a focused change.
2. Run the relevant local checks and open a pull request into `dev`.
3. Merge the completed slice into `dev`.
4. Open a release-candidate pull request from `dev` into `qa`.
5. Run the release-candidate checks and record results in the applicable QA document. Manual/editor/clean-machine/legal checks must be performed by a person where the matrix requires them.
6. If the candidate passes, open a pull request from `qa` into `main`.
7. Merge only the tested candidate into `main`. Delete the temporary feature branch and update the status document.

For a small maintenance change that is already on `dev`, the same promotion path still applies. Do not bypass `qa` merely because the diff is small.

## Evidence classes

Every result must say which class it belongs to:

- **Static:** file inspection, policy checks, syntax checks, or documentation checks.
- **Simulator:** generated or simulated behavior; useful evidence, but not editor confirmation.
- **Editor:** a person opened and exercised the generated project in FightingEngine.
- **Clean-machine:** the documented path worked from a fresh checkout/user/snapshot without hidden local state.
- **Legal/provenance:** the source and license records are sufficient for the intended use.

A lower evidence class never closes a higher one. In particular, simulator output cannot close an editor or clean-machine gate.

## Required local checks

Run the checks named by the affected contract. The public baseline is:

```text
python -m unittest discover -s 07_test/tools -p 'test_*.py' -v
python 07_test/tools/qa4_preflight.py
python -m py_compile <changed-python-files>
git diff --check
```

For simulator changes, also run the strict warning suite:

```text
python -W error::ResourceWarning -m unittest discover -s 07_test/tools -p 'test_*.py' -v
```

Use the full QA4 documents for release-candidate work:

- [`_shared/qa4_release_candidate_matrix.md`](_shared/qa4_release_candidate_matrix.md)
- [`_shared/qa4_fresh_install_runbook.md`](_shared/qa4_fresh_install_runbook.md)
- [`_shared/qa4_creator_toolbox_import.md`](_shared/qa4_creator_toolbox_import.md)

## Maintainer close-out

Before merging a candidate into `main`:

- the PR points to the intended `qa` candidate;
- required GitHub checks pass;
- the diff contains no prohibited assets or secrets;
- the QA record distinguishes automated, simulator, editor, clean-machine, and legal evidence;
- unresolved work is in `_shared/TICKETS.md` or the relevant character/game document;
- `main` remains buildable and understandable from a fresh checkout.
