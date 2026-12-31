# Current roadmap

This document is the short public roadmap. Detailed task state belongs in [`TICKETS.md`](TICKETS.md); release evidence belongs in [`project_status.md`](project_status.md); branch promotion rules belong in [`../WORKFLOW.md`](../WORKFLOW.md).

## Priority order

1. Start a fresh Tekken 8 system-mechanics audit from [`audits/tekken8_system_mechanics_handoff.md`](audits/tekken8_system_mechanics_handoff.md): inventory Wavu's Mechanics links and relevant subpages, save pages through Chrome as Single page, then map source-backed rules to Tekken 8 documentation, importer mechanics, tests and explicit gaps. Do not treat the current Paul-oriented page as complete or its simulator claims as editor-confirmed.
2. Record the mechanics audit coverage and unresolved adapter/test gaps in the Tekken 8 docs and project tracker; only then implement verified, in-scope mechanics and run focused regression without accepting unrelated Alice baseline changes.
3. Continue the manual QA4 acceptance boundary: clean Windows setup, new-game onboarding from a fresh legally owned source set, editor evidence, clean rebuild, and provenance.
4. Repair failures found by that run in the extraction, normalization, blueprint, specification, generation, or editor instructions.
5. Use the no-AI import planner and route cards on one fresh authorized source; add a route card only when its command and outputs are actually verified.
6. Finish the no-assets Training Dummy and prototype path; keep explicit Game Blueprint unknowns visible. Resume character, stage, UI, and game expansion when it improves the toolbox or supplies a needed regression case.

## Release boundary

The automated QA4 release candidate is merged into `main`. The project is currently **automated RC passed; manual QA4 acceptance pending**. Do not mark the manual gate complete from simulator output, static checks, or GitHub Actions alone.

## Working rule

New work starts on `dev`. A coherent candidate is promoted to `qa`, tested and documented, then promoted to `main`. Every open task must have an owner, a named evidence class, and an explicit blocked reason when it depends on a person, editor, clean machine, legal decision, or unavailable source data.
