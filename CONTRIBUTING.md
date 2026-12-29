# Send test results or changes

You need a free GitHub account, [Git](https://git-scm.com) and [GitHub's program gh](https://cli.github.com). With Claude Code, say "send my results" and it does the rest, asking you before anything is sent.
**A pull request is public from the first second, and closing it doesn't delete it.** So never send game files, built fighters, models, sounds or pictures from a game. The command below refuses them before anything leaves your computer.

## Test results from a QA package
Open PowerShell in the package's folder:
```powershell
.\Send results.cmd YourName
```
It shows what would be sent. Everybody can see the name; it needn't be your real one. If the list is right:
```powershell
.\Send results.cmd YourName --send
```
The first time you must sign in once: `gh auth login`. No account? Send the owner your marks and notes in a message instead.

## Take an open item, with or without an AI assistant
`.\pipeline items` lists them. How to let your Claude do one: [CONTRIBUTE_WITH_CLAUDE.md](CONTRIBUTE_WITH_CLAUDE.md).

## Changed scripts or guides
In your clone of this repository:
```powershell
.\pipeline submit changes "What you changed"
```
Then the same with `--send` at the end. It makes a copy (fork) of the project in your account when you have no write access, one clean commit without your private email address, and the pull request.

- Small and one subject at a time. Say what you tested; the full regression runs on the owner's computer before merging.
- Change sources, not built projects: [AGENTS.md](AGENTS.md) shows what is where. New symptoms go into [KNOWLEDGE.md](KNOWLEDGE.md).
- `.github/`, pictures and files over 300 KB: ask the owner in an issue.

## What happens then
GitHub checks the files again; for your first pull request the owner may have to start that. Then the owner reads it, asks or merges. Nothing changes before that.
