# Street Fighter IV system mechanics

Use the [release and source checklist](game.md) first. Check local menus, tables and scripts before consulting guides. These are research prompts for the selected build. Original values, implementation status and test results are unknown unless documented below.

## Controls

The [Ultra dataset](https://github.com/jpgnotgif/usf4-frame-data) uses LP/MP/HP and LK/MK/HK. Check the control screen and command list for directions, simultaneous presses and air actions. Measure input leniency separately.

## Health, damage and stun

Compare single hits, combos, counters and blocks. Record full health, damage formula, scaling, minimum damage, stun, hitstun, blockstun, recoverable health and round resets.

## Guard and defence

Verify guard input, hit levels, chip damage, guard breaks, armour, parries and evasions.

## Throws

Check commands, range, startup, escape inputs and windows. Track both participants through the throw and escape.

## Meters and forms

Record starting values, caps, gain, loss, costs and resets. Check whether any forms or timed states apply.

## Movement and reactions

Measure walking, dashes and jumps. Check launches, juggles, knockdowns, air recovery and wake-up options.

## Stage and match rules

Check boundaries, walls, ring outs, rounds, timer, win conditions and training-mode differences.

## Move data and cancels

Record the build, source row or script path and observed input-to-active sequence before converting frames. Compare hit, block and whiff for each hit, including Focus cancel opportunities.

## Build mapping and order of work

For each verified rule, follow the [mechanics contract](../../06_mechanics/CONTRACT.md) and check the [mechanics catalogue](../../_shared/mechanics_catalogue.md). Record the source, engine setting or code path, exact character or stage file and field, and implementation status. Add a test with setup, inputs and expected frames or state changes. Label simulator and editor results separately.

## Open points

Keep unresolved values null. Each gap affects only the decision listed.

| Unknown | Affected decision | Verification evidence |
|---|---|---|
| Installed edition, patch, character version, costume and path | Which files and tables to compare | Record the installation and selection screens alongside the local paths. |
| Package support and rig compatibility | Model and clip import | Check an owned, readable export for matching bones, bind pose, weights, costume parts and idle playback. |
| Axes, handedness, units and travel bone | Scale and root motion | Compare stance height and forward walk with gameplay. |
| Shader equivalence | Material matching | Compare the same costume and palette with a reference capture. |
| Sound bank locations and formats | Audio import | Identify readable banks and match a sample to gameplay. |
| Manifest coverage and missing converters | Inventory and transcription workflow | Compare a representative export with the inventory and check one normalized clip against its source. |
| Native timing, table patch and startup counting | Frame conversion | Match a dated build and source row to observed input, active frames, hitstop, recovery and first actionable frame. |
| Ultra BAC/BCM locations and compatibility | Use of Arcade Edition readers | Locate readable scripts and compare decoded commands and boxes with the same move in Ultra. |
| Input windows, health, damage and guard rules | Controls and combat settings | Compare command displays and measured single hits, combos, counters and blocks on the selected build. |
| Paired throw mapping and escape timing | Throw states | Capture both fighters during successful throws and escape attempts at different timings. |
| Meter changes and per-hit cancels | Resource costs and cancel windows | Log gauges and Focus cancel attempts per hit on hit, block and whiff. |
| Recovery, boundaries and match settings | Movement and stage rules | Compare knockdowns, wake-up, edge interactions and round endings in matches and training. |
| Engine support per rule | Build destinations and test status | Identify the documented setting and target field, then record simulator and editor observations separately. |
