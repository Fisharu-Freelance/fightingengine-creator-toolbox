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

### Proposed editor checks

Use [Ultra on Windows and the selected character version](game.md) throughout. The [source inventory](game.md#what-the-tools-read) distinguishes EMO/EMA pose evidence from Arcade Edition BAC/BCM research. Treat CSV entries as hypotheses until matched to a patch and replay. The [manifest tool](../../01_extract/build_manifest.py) targets FModel exports. Its coverage here is unknown. Compare file lists before relying on its missing-file report.

| Rule | Capture on the selected build, then compare in the editor |
|---|---|
| Controls | From idle in each facing tap all six attacks, then offset each chord by one frame per trial. Match the action and acceptance boundaries. |
| Damage and guard | Repeat one attack alone, late in a combo, as a counter and against standing and crouching guard. Match health, stun, chip, pushback and first free frames. Repeat against Focus to isolate armour and recoverable life. |
| Throws | Step across the reach boundary, then shift escape presses through the grab and recovery. Match paired states, immunity, release side and damage. |
| Meters and forms | Record Super and Revenge separately at start, on hit, block, miss, taking damage, spending and round change. Compare caps and eligibility just below and at each measured EX, Focus cancel, Super or Ultra threshold. Applicability and costs remain unknown. |
| Movement and stage | Compare walk and dash distance, jump arc, launch follow-ups, techs and wake-up at center and corner. Match positions, facing and first free frame. |
| Match | Compare settings, clock ticks, KO, double KO, equal and unequal timeouts, rematch and training resets. Match outcome and carried resources. |
| Move data | The [Ryu table](game.md) lists two damage entries for HP Shoryuken. Measure connected hits and individual deltas before setting expectations. Shift Focus input around each active interval on hit, block and miss. Compare accepted transitions and costs. For Ken independently verify the first two cancel flags. |

### Recording controls and move data

For these logs LP/MP/HP mean light/medium/heavy punch and LK/MK/HK the corresponding kicks.
Use f/b relative to facing, u/d for up/down, df for down-forward, + for simultaneous inputs and commas for sequence.
This is transcription notation. Native commands and tolerance remain unknown. Capture the command list and both facings for guard, crouch, walk, dash, jump and air actions. Check whether run, hop, evade and sidestep apply. Vary tap gaps and buffered input lead separately.

Attach the build, fighter, source row or replay ID and numbered frames to each move. Log input, action onset, each active interval, freeze, recovery and each actor's first free frame. Derive advantage as defender free frame minus attacker free frame on the same timeline. Test chains, stance changes and special or super cancels at both window edges and one frame outside on hit, block and miss. Native timebase and counting remain unknown. Use [60 fps clips](../../02_normalize/CONTRACT.md) and one-based inclusive frames only for the target.

| Evidence | Candidate fields in [03_spec/character_spec.json](../../_shared/spec_format.md) |
|---|---|
| Input traces and movement | buttons, keys, button_names, movement_lists and states[].commands (input.steps, input.window, start, end, execute, target) |
| Poses, hits and recovery | states[].game_move, clip, frames, hits[].active, segments, damage, level, next |
| Guard, counters, launch and throws | guard_reaction, counter_reaction, air_reaction and paired states for thrower and victim |

See [mechanics](../../06_mechanics/CONTRACT.md) and the [catalogue](../../_shared/mechanics_catalogue.md) for candidate input_buffer, power_crush and damage_scaling settings in `06_mechanics/mechanics_<name>.json`. Whether a local `damage_rules.json` is needed remains unknown. Meter, special defence, stage and match destinations and game-specific support are unknown. Keep unresolved fields null in research drafts. All tests here are proposed and unrun. Pass only when replay and editor match under the same conditions. Record simulator results separately.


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
| Which additional rules apply? | Defence, throws and stage | Check guard gauge, crush and break, air, command, hit and rear throws, ledges, hazards, ring out and team options against menus and paired trials. Record explicit exclusions only with evidence. |
