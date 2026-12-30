# Git branch audit

Audited: 2026-12-30

Repository: `Fisharu-Freelance/fightingengine-character-pipeline-v1`
Canonical working tree: `E:\AI Projects\FightingEngine Character Creation Pipeline`

## Current state

| Ref | SHA | Relationship to `main` | Policy |
|---|---|---:|---|
| `main` | `abd0c5d97bea6c8e11d45fa8bc32abe0c04642e3` | canonical | protected; receives reviewed coordinator changes |
| `qa/3` | `5f6ca97684991e0d1d22244dcf7d54df07af7dcb` | 22 commits behind, 1 unique commit | untouched QA baseline |
| `qa/2` | `0db8323d08d28fc87eb0d496bd19807ab63023e9` | 57 commits behind, 1 unique commit | untouched QA baseline |
| `qa/1` | `39827b5b1d41fb2488ed30d7dac21e4275bc5532` | 73 commits behind, 1 unique commit | untouched QA baseline |
| `qa/latest` | `9c43d0b009430fd9eaf4e953316c84f8c943318` | 7 commits behind | historical QA/prototype baseline |
| `creator-kit` | `40520b1003ee3c9913c1c4632bacd799c8edd5d3` | 5 commits behind | historical contributor branch |
| `docs/admin-bypass-merge-policy` | `52b5c74f42efef9c8fda55c36d30917228d3d4cd` | 3 commits behind | merged documentation branch |

The branch comparisons are against the current remote `main`. No QA branch was advanced,
rebased, deleted, or merged during this audit.

## Pull requests

- PR #1, `creator-kit` -> `main`, is merged.
- PR #2, `docs/admin-bypass-merge-policy` -> `main`, is merged.
- No open pull requests were reported by GitHub during this audit.

## Preservation refs

The previous tips are also retained as tags:

- `archive/before-e`
- `archive/creator-kit`
- `archive/qa-1`
- `archive/qa-2`
- `archive/qa-3`
- `archive/qa-latest`
- `archive/docs-admin-bypass-merge-policy`

## Operating rule for bots

Bots work from isolated clones on `creator-kit` or a task branch. They may not push to
`main`, modify QA branches, force-push, or commit assets/secrets. The coordinator verifies
the changed-file allowlist, the shortest task-specific test, and the resulting commit/PR
before any change is merged.
