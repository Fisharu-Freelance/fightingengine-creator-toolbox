# Agent rules for this repository

These rules apply to every model and every subagent: Claude, GPT, a local model, or a person using an assistant. Repo files point here; they do not restate these rules.

## Context rules

1. **Load only what the map names.** Search first (`git grep`, `rg`), then read the lines you need. Do not read a file over 600 lines from start to end.
2. **Keep command output short.** Send long test, build and regression output to a log file and read its last lines. Report the counts and the failures, not the whole log.
3. **Delegate only when told to.** Use a subagent when the user asks, or when the task prompt names the parts to hand out. Give it the exact files and the check to run.
4. **Match effort to the task.** Routine edits and lookups need little reasoning. Missing context is fixed by finding the right file, not by thinking longer.
5. **Keep state in files, not in the chat.** Progress and open items go where "Where to write" in `AGENTS.md` says. A new session starts from those files.
6. **Verify before stopping.** After a change to a `.py` file, run the check that covers it and report the result. If you cannot run it, say why.
7. **One item at a time**, by the simplest route that works.

## Git and changes

- Start each change on the branch that `WORKFLOW.md` names for that repository. In the Toolbox the flow is `dev` → `testers` → `main` (owner decision, 2027-01-01): owner work branches from `dev` and merges back with `--no-ff`; `testers` takes public pull requests and promotion from `dev`; `main` takes changes only from `testers`, with the owner's approval. Never commit directly to a trunk branch.
- Commit only when the task asks. Push only with the owner's approval.
- Use the GitHub noreply address as the commit author. Do not use a private address.
- **Agent trailer:** none. Commits carry no agent trailer (owner decision, 2027-01-01).
- Do not stage, reset, clean, delete, or rewrite anything you did not create. Preserve other sessions' uncommitted work. Before any destructive step, follow the backup rule in PREFERENCES.

## Acceptance and evidence

- **Regression baselines are not accepted by an agent.** `--accept`, `--save` and `--anyway` need the owner's explicit approval for each run. Owner approved for every repo (2027-01-01).
- The user tests by hand in the editor. A simulator result is "works in the simulator", never "confirmed".
- Report each result with its evidence class: static, build, simulator, editor, clean-machine, or legal.

## Files and data

- Never commit game assets, engine files, decryption keys, credentials, personal data, or `.blend` files to a public repository. `.gitignore` and `check_submission.py` are the checks for this.
- Generated projects are rebuilt from their sources. Change the sources, not the generated project.
- Backups: the repo's backup command copies game files. Run it only when the owner has approved the backup for that push, and check its result.
