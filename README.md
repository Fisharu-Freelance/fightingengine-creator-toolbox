# FightingEngine Creator Toolbox

The **FightingEngine Creator Toolbox** is an open workflow for turning a person's own game files, original designs, or legally usable reference material into characters, stages, and playable test projects for FightingEngine.

The repository is not a collection of finished game assets. It provides the contracts, research structure, adapters, generators, tests, documentation, and safe contribution rules needed to make new FightingEngine content reproducibly.

## What the Creator Toolbox does

- explains how to inspect an input source without publishing proprietary files;
- records a game's controls, rules, moves, formats, and unknowns in a reusable Game Blueprint;
- extracts and normalizes source data into an auditable intermediate form;
- generates FightingEngine character, stage, and Training Dummy projects;
- supports original/no-game-asset prototypes and legal reference workflows;
- separates simulator evidence from editor and human confirmation;
- provides regression, policy, and clean-install checks for contributors and maintainers.

The roster in `characters/` is a functional test suite and a set of plug-and-play examples. The reusable toolbox workflow is the primary product.

## Current project status

- **Repository:** `Fisharu-Freelance/fightingengine-creator-toolbox`
- **Default branch:** `main`
- **Branch model:** `dev` → `qa` → `main`
- **QA4 automated release candidate:** passed and merged into `main` in PR #5.
- **Manual QA4 gates:** fresh Windows install, fresh legally owned source import, FightingEngine editor validation, clean rebuild, and provenance evidence still require a human run. They are not claimed from CI or simulator output.
- **Public CI:** policy checks, Python syntax, and whitespace/file-safety checks run on pull requests and protected release branches.

The authoritative work list is [`_shared/TICKETS.md`](_shared/TICKETS.md). The current release and verification boundary is [`_shared/project_status.md`](_shared/project_status.md).

## Quick start

This project is a source-and-documentation pipeline. It does not include FightingEngine, proprietary game files, extracted commercial assets, credentials, or generated private projects.

1. Install the FightingEngine version and any optional tools named by the task.
2. Clone this repository and open a terminal at its root.
3. Start with this README and [`_shared/by_hand.md`](_shared/by_hand.md).
4. Run the repository entry point:

```text
.pipeline
```

On systems where the Windows command wrapper is unavailable, use the equivalent Python command shown by the relevant guide. For a system-capacity plan, run `.\pipeline system --measure` without `--apply` first.

For a clean, no-assets acceptance run, use [`_shared/fresh_user_no_assets_test.md`](_shared/fresh_user_no_assets_test.md). For the QA4 fresh-install and new-game workflow, use [`_shared/qa4_fresh_install_runbook.md`](_shared/qa4_fresh_install_runbook.md) and [`_shared/qa4_creator_toolbox_import.md`](_shared/qa4_creator_toolbox_import.md).

## Repository map

| Area | Purpose |
|---|---|
| `01_extract/` | Read an owned source set and produce extraction data. |
| `02_normalize/` | Convert extracted data to stable intermediate forms. |
| `03_spec/` | Define engine-ready behavior and source mappings. |
| `04_assets/` | Work with permitted, local asset inputs. |
| `05_generate/` | Generate FightingEngine projects from specs. |
| `06_mechanics/` | Shared mechanics and behavior contracts. |
| `07_test/` | Regression tools, policy checks, QA packages, and test contracts. |
| `characters/` | Reference fighters, their status, rules, and edit lists. |
| `games/` | Game-specific blueprints, mechanics, and source notes. |
| `_shared/` | Public guides, contracts, workflow documents, and project tracking. |
| `.github/` | Pull-request templates, issue forms, and public CI. |

Load only the documentation named by [`AGENTS.md`](AGENTS.md) for the task at hand. Do not treat generated projects as source; generated output is disposable and is rebuilt from repository inputs.

## Branch and release workflow

The project uses three long-lived branches:

- **`dev`** — all new work starts here, normally through a pull request or a small local change followed by a pull request.
- **`qa`** — the release-candidate branch. A tested slice is promoted from `dev` to `qa`; QA evidence is recorded here.
- **`main`** — the public, releasable branch. Only a tested QA release candidate is promoted from `qa`.

The normal path is:

```text
dev change → PR to dev → PR dev → qa → QA and evidence → PR qa → main
```

Do not push directly to `main`. Keep pull requests focused, run the checks named in the affected contract, and state whether each result is simulator-only, editor-tested, or documentation-only. See [`WORKFLOW.md`](WORKFLOW.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Safety and provenance

Do not commit or upload:

- ROMs, ISOs, BIN/CUE sets, proprietary game files, extracted commercial assets, or generated private projects;
- FightingEngine engine files when they are not part of the public project;
- credentials, keys, tokens, personal data, or connection strings;
- `.blend` files or other large private source files unless a public license and explicit project policy allow them.

A source may be inspected locally when the user has the required rights. The repository should contain the transformation logic, clean-room notes, format knowledge, legal/provenance records, and generated-source specifications—not the private source data itself.

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md), then the task-specific contract in `AGENTS.md`. A good pull request includes the exact files changed, commands run, evidence classification, known gaps, and any manual/editor work that remains. Unknown behavior stays explicitly unknown; do not invent commands, timings, assets, or licenses.

## License and rights

See [`LICENSE`](LICENSE) for the repository license. That license does not grant rights to third-party game files or assets. Contributors are responsible for having the right to use anything they supply locally and for keeping restricted material out of public commits.
