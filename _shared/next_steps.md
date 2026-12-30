# Current roadmap

This document is the short public roadmap. Detailed task state belongs in [`TICKETS.md`](TICKETS.md); release evidence belongs in [`project_status.md`](project_status.md); branch promotion rules belong in [`../WORKFLOW.md`](../WORKFLOW.md).

## Priority order

1. Close the manual QA4 acceptance boundary: clean Windows setup, new-game onboarding from a fresh legally owned source set, editor evidence, clean rebuild, and provenance.
2. Repair any failures found by that run in the extraction, normalization, blueprint, specification, generation, or editor instructions.
3. Finish the no-assets Training Dummy and prototype path so a new creator can produce a useful result without proprietary game files.
4. Complete Game Blueprint coverage and keep explicit unknowns visible.
5. Resume character, stage, UI, and game expansion only when it improves the toolbox or supplies a needed regression case.

## Release boundary

The automated QA4 release candidate is merged into `main`. The project is currently **automated RC passed; manual QA4 acceptance pending**. Do not mark the manual gate complete from simulator output, static checks, or GitHub Actions alone.

## Working rule

New work starts on `dev`. A coherent candidate is promoted to `qa`, tested and documented, then promoted to `main`. Every open task must have an owner, a named evidence class, and an explicit blocked reason when it depends on a person, editor, clean machine, legal decision, or unavailable source data.
