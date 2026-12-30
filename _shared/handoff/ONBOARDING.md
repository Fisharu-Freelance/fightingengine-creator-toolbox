# Onboarding for a Claude that takes over a piece of this project

Two larger jobs with a brief of their own (someone may be on them: ask the owner first; everything smaller is in `.\pipeline items`): **Skullomania's model and 3D half** ([skullomania.md](skullomania.md)) and **a finished UI theme**, the tool for it is built ([ui_themes.md](ui_themes.md)).
They touch different files, so two people can do them at the same time. One conversation should do one job.

## On GitHub
| Page | Link |
|---|---|
| The project | [github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1) |
| The latest test version | [branch qa/latest](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/qa/latest); frozen ones: `qa/1`, `qa/2`, `qa/3` |
| This document, always the newest | [ONBOARDING.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/handoff/ONBOARDING.md) |
| Job 1, Skullomania | [skullomania.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/handoff/skullomania.md), his [folder](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/characters/skullomania), tools for [Fighter Maker](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/games/fighter_maker) and [EX2 Plus](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/tree/main/games/street_fighter_ex2_plus) |
| Job 2, UI theme tool | [ui_themes.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/handoff/ui_themes.md), [what can be changed](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/ui_customisation.md), [ui_theme.py](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/05_generate/tools/ui_theme.py) |
| Map, guide by hand, known problems | [AGENTS.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/AGENTS.md), [by_hand.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/by_hand.md), [KNOWLEDGE.md](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/KNOWLEDGE.md) |

## For the person
Unpack the QA package, open its folder in Claude Code and say "I want to work on Skullomania" or "I want to work on the menu themes".
Claude does the setup and asks before it installs anything. You only install FightingEngine 0.1.0 and sign in to GitHub when asked.

## For Claude: set it up yourself
Skip what is done already. Say in one line what you did; ask only where it says so.
1. Check: FightingEngine 0.1.0 (the person installs it from https://fightingengine.com), Git, `gh`; for Skullomania also Blender 4.4 or newer with FightingEngine's add-on ([by_hand.md](../by_hand.md)). Missing? Offer `winget install Git.Git`, `GitHub.cli`, `BlenderFoundation.Blender` and wait for a yes.
2. Clone `https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1.git` (no account needed) outside the QA package.
3. Copy the **contents** of the package's `Claude work\Copy into the repository` into the clone. `git status` must stay clean afterwards: these files are private.
4. Skullomania: copy the package's `Projects\TekkenDummy` to `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0\Projects`. One there already? Ask.
5. Run `.\pipeline` (programs) and `.\pipeline system` (how many engine tests at once), solve what they report.
6. Make the branch: `skullomania-3d` or `ui-themes`. Commit there as you like. To send work: `.\pipeline submit changes "<title>"` shows the list and refuses private files, `--send` makes the pull request, also without write access ([CONTRIBUTING.md](../../CONTRIBUTING.md)). The person runs `gh auth login` once and says yes before each `--send`.
7. Read `AGENTS.md`, then the brief, and begin with its first open step.

## For Claude: the project in one minute
**Goal:** anyone with their own copy of a game can bring a fighter from it into FightingEngine, by hand with scripts and a guide, or with an assistant.
Playable, in testing (QA 3.2): Paul (Tekken 8), Alice (Bloody Roar Extreme), Terry (KOF: Maximum Impact), Donald (MUGEN), Zaki and Powered Akira (Project Justice). Next: Skullomania (Street Fighter EX2 Plus, Fighter Maker) and Jessica, an original fighter. Everything open: `.\pipeline items`.

| Question | Where |
|---|---|
| What is where, what to load for which task | `AGENTS.md` (always first) |
| How a fighter is built, step by step | `_shared/new_character.md`, `_shared/by_hand.md` |
| Something looks wrong in the game | the symptom table in `KNOWLEDGE.md`: search it, don't read it whole |
| What the engine can do | `SDK/Documentation/en/guide` in the FightingEngine folder |
| Which code does what | `_shared/code_map.md` |

## How the owner works
- Copy the original game's logic. Data from the game's files comes first, the web only fills gaps. Behavior matters more than exact animation.
- Look things up in the manual before guessing. Say plainly what was not tested.
- The owner tests by hand in the **editor**, not in the main game, and only after everything works in the simulator.
- Built projects are never edited by hand: change the source, build again.
- Every step must also be possible for a person without an assistant. Update the documents while working and keep them short.
- Ask before downloading anything, and before deleting something you didn't make. No decryption, no AES keys, no typing of passwords.
- The repository is public: no game files, engine files, `.blend` files or personal data in it. `.gitignore` covers the usual places; still read `git status` before each commit.

## Two things that cost us hours
- In a test, a fighter who stands still may guard by himself (Paul and Alice do). "No damage" is not yet a miss: look at the states in the trace.
- Never build a project, use Blender or start other engine tests while a long test series runs. The results change.

## When you stop
Write the hand-back note that the brief describes, then send everything with `pipeline submit`. The next reader has only that note, not your conversation.
