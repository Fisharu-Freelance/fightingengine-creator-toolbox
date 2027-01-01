# User guide audit

Evidence class **STATIC**. Scope covers the nine guides below and their local links. Source inspection establishes command syntax and prerequisites. It cannot certify a playable import.

| Guides | Repository evidence and findings |
|---|---|
| README.md, WORKFLOW.md, CONTRIBUTING.md | Compared the stage tree, pipeline.cmd, issue templates, CI branch filters and QA4 matrix labels. Corrected the launcher, stage map and clone sequence. Linked the repeated promotion sequence to WORKFLOW.md. |
| AGENTS.md | Checked guide paths, clone assumptions and the pre-push hook in `_shared/tools/backup.py`. A push can proceed after backup failure. |
| _shared/by_hand.md, _shared/ai_assisted_import.md, _shared/new_character.md | Compared pipeline.py dispatch, templates, recipe overrides, _shared/steps.json, 01_extract/routes.py and build_character.py. Distinguished planning, extraction, simulator play and hand checks. |
| _shared/qa4_fresh_install_runbook.md, _shared/qa4_creator_toolbox_import.md | Compared the 17 worksheet rows and separate matrix decisions in 07_test/qa/CT-013.md with the runbook, blueprint registry, manifest helper, generator outputs and submit.py arguments. |

## Checks

Checked local Markdown destinations and heading fragments, reviewed the diff and ran `git diff --check`. QA4 repository preflight and all seven test_routes.py tests passed. Read-only CLI checks showed the scoped fighter_maker card and 19 Paul steps.

## Residual gaps

- **QA4 row 3 remains blocked on a clean install.** check_system.py requires an existing Paul project. Successful measurement calls simulate.save_settings and writes 07_test/system.json. The worksheet requires a usable plan without applying settings. Keep the stop rule until the tool and acceptance criteria agree.
- **Row 17 requires network access.** The changes preview fetches main even without --send. It was inspected only. Check coverage, redaction and sharing rights by hand.
- No external URL, live GitHub settings, historical release, hardware timing or per-game compatibility verification. Dynamic paths depend on local inputs. A missing-file category report cannot prove completeness.
- Fresh Windows setup, authorized extraction, build and clean rebuild, simulation, editor checks, original-fighter conversion, provenance and owner sign-off remain untested here. Preserve the first failure and private evidence outside the checkout. No release gate is closed by this audit.
