# Development and release workflow

This repository has three long-lived branches, promoted in one direction: `dev` → `testers` → `main`.

## Branches

| Branch | Purpose | Rule |
|---|---|---|
| `dev` | Owner's integration branch. Owner work lands here first. | Changes arrive by merge from a focused branch, with `--no-ff`. Not a public target. |
| `testers` | Pull requests from public testers and contributors; the owner's promotion from `dev` | Changes arrive by pull request. The automated checks must pass. No approval is required. |
| `main` | Public, releasable state | Changes arrive by pull request from `testers` only. The owner's approval and the automated checks are required. No force-push, no deletion. |

Short-lived branches are deleted after their pull request is merged or their merge is complete.

## Standard path (contributors)

1. Fork the repository. Organization membership is not needed.
2. Create a branch from `testers` for one focused change.
3. Run the relevant local checks and open a pull request into `testers`.
4. When the checks pass, the pull request is merged into `testers`.
5. The owner opens a pull request from `testers` into `main`, records the evidence class of each result, and approves it.

## Owner path

1. Create a short-lived branch from `dev` for one focused change.
2. Run the checks, then merge into `dev` with `--no-ff`.
3. When `dev` holds a tested set of changes, promote it to `testers` by pull request (or `--no-ff` merge when the checks are run locally).
4. Promote `testers` to `main` only with the owner's approval, as in step 5 above.

Manual, editor, clean-machine and legal checks must be performed by a person where the QA matrix requires them.

## Evidence classes

Every result must say which class it belongs to:

- **Static:** file inspection, policy checks, syntax checks, or documentation checks.
- **Build:** generator logs, lint results and project inventories establish what was built. Editor validation remains separate.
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

- the PR comes from `testers` or from a focused branch;
- required GitHub checks pass;
- the diff contains no prohibited assets or secrets;
- the QA record distinguishes automated, simulator, editor, clean-machine, and legal evidence;
- unresolved work is in `_shared/TICKETS.md` or the relevant character/game document;
- `main` remains buildable and understandable from a fresh checkout.
