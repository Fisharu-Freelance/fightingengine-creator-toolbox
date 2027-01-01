# Current roadmap

This document is the short public roadmap. Detailed task state belongs in [`TICKETS.md`](TICKETS.md); release evidence belongs in [`project_status.md`](project_status.md); branch promotion rules belong in [`../WORKFLOW.md`](../WORKFLOW.md).

## Priority order

Version 1 is one fighter, Paul from Tekken 8: someone with their own copy of the game can clone this repository, follow one documented command sequence and get him working in FightingEngine, confirmed by the test pipeline.

1. Finish one clean path for Tekken 8: the adapter behind `01_extract/CONTRACT.md` and its readers in `games/tekken8/adapter/` are in place; what is left is running every step from a fresh clone. A separate workspace folder for stage outputs comes after version 1.
2. Audit the Tekken 8 rules (CT-018): game data first, then the Wavu Wiki, then Applay's Tekken 8 Library for combos and setups. Keep the rules for every character apart from Paul's own. Record the gaps before changing any mechanic.
3. Make Paul buildable without private files, then build him twice from a fresh clone with the same result.
4. Continue the manual QA4 acceptance boundary: clean Windows setup, new-game onboarding from a fresh legally owned source set, editor evidence, clean rebuild, and provenance.
5. Repair failures found by that run in the extraction, normalization, blueprint, specification, generation, or editor instructions.
6. Use the no-AI import planner and route cards on one fresh authorized source; add a route card only when its command and outputs are actually verified.
7. Finish the no-assets Training Dummy and prototype path; keep explicit Game Blueprint unknowns visible. Resume character, stage, UI, and game expansion when it improves the toolbox or supplies a needed regression case.

## Release boundary

The automated QA4 release candidate is merged into `main`. The project is currently **automated RC passed; manual QA4 acceptance pending**. Do not mark the manual gate complete from simulator output, static checks, or GitHub Actions alone.

## Working rule

Changes reach `testers` and `main` by pull request only, as [`../WORKFLOW.md`](../WORKFLOW.md) describes. Every open task must have an owner, a named evidence class, and an explicit blocked reason when it depends on a person, editor, clean machine, legal decision, or unavailable source data.
