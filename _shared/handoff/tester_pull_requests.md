# Pull requests from testers (owner's page)

How testers send: [CONTRIBUTING.md](../../CONTRIBUTING.md). Built 28 December 2026: `07_test/tools/submit.py`, `check_submission.py`, `.github/workflows/check-files.yml`.

- Anyone with a GitHub account can open one from a fork; nothing changes in `main` until the owner merges.
- A pushed game file is public at once, and closing the pull request doesn't remove it ([GitHub's page](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)). So the check runs **on the tester's computer first**; GitHub's is the second net and also sees files that a later commit deleted.
- The check takes only known kinds of plain text up to 300 KB and refuses private folders, files of numbers (motions, models), email addresses, user paths and keys. Somebody who pushes by hand can get around the first one.
- It can't judge everything: a small table of game values passes. **Read each pull request before merging.**

## For the owner
1. A first-time sender's check may wait for "Approve workflows to run" on the pull request.
2. Red check: open its log; it names file and reason. Game file inside? Close the pull request, ask the sender to delete the fork, then GitHub support to remove it.
3. Results: read `testing/`, move problems into the edit lists. Code: apply it in the working folder, build, run the regression, then merge. A title with `[CH-001]` or similar finishes an open item: remove it from `_shared/open_items.json`.

## Protection of `main` (on since 28 December 2026)
Rule "Protect main" in the repository's Settings > Rules > Rulesets: others change `main` only through a pull request with a green `check-files` and one approval by somebody other than the last person who pushed; nobody but the owner can delete or overwrite it.
The owner (role admin) is excepted and can push directly. So give helpers the role "Write", never "Admin". To switch it off: the same page, Enforcement status > Disabled.
