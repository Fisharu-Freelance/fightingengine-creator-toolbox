# Technical documentation audit

## Scope

Reviewed the [code map](../code_map.md), all eight stage contracts from intake through testing and the six existing audits. Checked relative Markdown links and heading targets, then compared selected commands, paths and implementation claims with tracked source. Historical findings were checked against repository history. This review covers documentation and local tooling only.

## Verified corrections

- The code map now reaches the root workflow, distinguishes crouch and jump frames from pushback, and points to `state_text()` for default combo rules. See [add_push.py](../../03_spec/tools/add_push.py) and [gen_fe.py](../../05_generate/tools/gen_fe.py).
- The [extraction contract](../../01_extract/CONTRACT.md) now uses the same root-relative export folder for the manifest and checkpoint. Git ignores `01_extract/raw/`. A root-level `raw/` folder lacks that directory rule.
- The [test contract](../../07_test/CONTRACT.md) and code map now describe the shared baseline. [find_combo.py](../../07_test/tools/find_combo.py) saves timings beside its input. In [regression.py](../../07_test/tools/regression.py), `combos()` reads Paul's results. Other built fighters can supply named cases through their test files.

## Reading the earlier audits

Revision `485f283` immediately precedes the four blueprint audits and their verification report. For example, run `git show 485f283:games/street_fighter_4/game.md` to see the six attacks at line 9. The same change that added the audits also edited the guides. Later edits shifted more references.

The [Street Fighter IV guide](../../games/street_fighter_4/game.md) now links its mechanics page. The [Third Strike guide](../../games/street_fighter_3_third_strike/game.md) describes revision matching. [Bloody Roar Extreme](../../games/bloody_roar_extreme/game.md) has a tool handoff and checks. [KOF Maximum Impact](../../games/kof_maximum_impact/system_mechanics.md) distinguishes native throw breaks from the shared build rule. Keep the original test proposals for evidence still missing.

The [route coverage audit](ct006_route_coverage.md) agrees with the [index](../../games/blueprints.json). All 13 guide paths resolve. Four routes are verified, four partial and five unknown. Each unknown card has zero steps.

## Unresolved questions

- Which installed add-on and editor versions enforce the stage 4 pose thresholds and stage 6 power-bar limits? This review did not exercise either application.
- Where are the original data offsets or guide passages for Terry's native throw-break windows? The current mechanics page still marks the locator unknown.
- Can the proposed Street Fighter IV rig and idle be imported on one skeleton? A blocked planner result leaves that asset check open.
