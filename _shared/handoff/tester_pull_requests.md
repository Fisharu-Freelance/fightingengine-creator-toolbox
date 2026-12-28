# Pull requests from testers: findings and proposal (28 December 2026, not built)

## How it is now
- Public repository, forks allowed: **anyone with a GitHub account can already open a pull request from a fork.** No invitation needed, and nothing changes in `main` until the owner merges.
- Missing: `main` has no protection, no contribution guide, no form for pull requests, no automatic check. `test_results.json` is ignored by git, so test results can't be sent this way yet.

## The real risk: game files
- A fork of a public repository is public. A game file is out **as soon as it is pushed**, before any check of ours runs, and closing the pull request doesn't remove it: GitHub keeps it reachable through the pull request and the fork ([GitHub's page](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)).
- GitHub's rules that refuse files at the push exist only for private and internal repositories.
- So the check has to run **on the tester's computer before the push**; one on GitHub is only the second net.

## Proposal
| # | What | Who does it |
|---|---|---|
| 1 | `pipeline submit`: makes a branch, takes only allowed files (test results and notes as text, or changed scripts and documents), refuses game files, large files, personal paths and addresses, shows the list, asks, then pushes to the fork and opens the pull request | tool, run by the tester's Claude |
| 2 | Results go to `testing/qa-<number>/<tester>/`; the tester picks the name shown there | tool |
| 3 | The same check as a GitHub Action, read-only, without secrets | GitHub |
| 4 | `CONTRIBUTING.md` and a short form for pull requests | documents |
| 5 | Protect `main`: changes only through a pull request with a passed check; the owner may still push directly | owner's yes: repository setting |
| 6 | Testers use forks; write access only for people who work on a job for a long time | owner invites |

A fighter's rules change through the source files, never through built projects. The full regression can't run on GitHub (it needs the engine and the fighters): the owner's computer runs it before merging.
Without a GitHub account a tester sends the folder `Results` instead.
