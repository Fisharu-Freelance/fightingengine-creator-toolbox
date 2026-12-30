See [AGENTS.md](AGENTS.md) for the map, what to load and the working rules.

# Context and token rules (every model, every subagent)

These apply to all work in this project. Hooks in `.claude/settings.json` enforce items 1 and 5.

1. **Keep context small.** Load only the files in the map in `AGENTS.md`. Do not read whole large files: read with `offset`/`limit` or `Grep` first. A read of a file over 600 lines without a range is blocked.
2. **No subagents unless the user asks.** Do not start subagents on your own initiative. Do broad searches directly with `Grep` and ranged reads. Subagents in `.claude/agents/` (`explorer`, `reviewer`) run only when the user names them.
3. **Match effort to the task.** Routine edits and lookups: keep effort at `medium` or lower. Hard reasoning or long agentic runs: `high` or `xhigh`. Do not raise effort to compensate for missing context.
4. **Keep state in files, not in memory.** Progress and open items go in `characters/<name>/edit_list.md` or `KNOWLEDGE.md`. A new session starts from those files and `python pipeline.py status <name>`, not from earlier chat.
5. **Verify before stopping.** After any change to a `.py` file, run the relevant check (`07_test/tools/regression.py`, `checklist.py`, or `check_system.py`) and report the result. If you cannot run it, say why in the reply. A Stop hook blocks the end of a turn that edited code without a check.
6. **Work one item at a time.** Finish, verify and record one request before starting the next. Prefer the highest-priority unfinished item in `edit_list.md`.
7. **Prefer simple solutions.** Use the direct tool (a grep, a file read, a single command) before a subagent or a new script. Add complexity only when the simple route is shown not to work.
8. **Rules with no exceptions belong in hooks.** Guidelines belong here. Do not rely on this file to block anything.

The `explorer` and `reviewer` subagents are optional and used only on the user's request.
