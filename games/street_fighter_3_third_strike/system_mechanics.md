# Street Fighter III: 3rd Strike: the game's rules, and how to build them

Start with the [source guide](game.md) for Japan 990512 NO CD (`sfiii3nr1`). Use MAME PNGs for poses and FBNeo with Training Lua for input and box observations. Align the two runs by first action frame. Keep Lua tables reference-only. No automatic conversion is established.

## Controls

The [capture guide](game.md#by-hand) lists LP, MP, HP, LK, MK and HK for verification. Directional inputs, simultaneous presses and input leniency are unknown.

## Move data

Record startup to first active frame, active frames, hitstop, recovery, advantage and cancel windows per move. Source timing conventions are unknown. The [spec](../../_shared/spec_format.md) uses inclusive frames starting at 1. Verify the source timebase before converting to [60 fps clips](../../02_normalize/CONTRACT.md).

## Health, damage and stun

Full health, damage formula, minimum damage, combo scaling, counter-hit effects, stun, hitstun, blockstun, health recovery and round reset are unknown. Compare single, repeated and counter hits through the next round with training refills disabled where possible.

## Guard and parries

Guard input and levels, chip damage, guard breaks, armour, parry windows and dodge options are unknown. Compare standing, crouching and airborne responses to the same strike. Log parry attempts from neutral and during block stun separately.

## Throws

Throw commands, range, startup, escape inputs and windows, and invulnerability are unknown. Capture both actors after wake-up and during recovery to locate the first throwable frame.

## Meters and forms

Super Art selection, starting meter, gain, loss, costs, caps, round resets and whether forms apply are unknown.

## Movement, falling and recovery

Steps, runs, jumps, launcher reactions, juggle limits, air recovery and wake-up options are unknown.

## Stage and match rules

Wall behaviour, ring-outs, rounds, clock and win conditions are unknown.

## Build mapping and tests

Use [Japan 990512 NO CD](game.md#which-release) throughout. Sources below identify where to look for evidence. Tests are proposed. Engine support and prior test results are unknown. Compare editor results with the same recorded inputs and conditions once expectations are established.

| Rule | Source | Engine setting | Game-specific output path | Status | Test | Expected outcome |
|---|---|---|---|---|---|---|
| Controls | [FBNeo input overlay](https://github.com/Grouflon/3rd_training_lua#readme) | buttons, keys | Unknown | Unknown | From idle, tap each attack separately in both facings. | Unknown action per input |
| Move data | [Training recorder](https://github.com/Grouflon/3rd_training_lua/blob/master/src/framedata.lua) and [fighter tables](https://github.com/Grouflon/3rd_training_lua/tree/master/data/sfiii3nr1/framedata) | states.hits, commands | Unknown | Unknown | Replay jab and launcher on hit and block. Shift the follow-up by one frame per trial. | Unknown active frames, advantage and cancel limits |
| Health, damage and stun | [FBNeo overlays](game.md#what-the-tools-read) | states.damage for base hits | Unknown | Unknown | From the same health, compare a jab alone and after a prior hit. Record health, stun and first actionable frame. | Unknown changes and recovery frames |
| Guard and parries | [Replay procedure](game.md#by-hand) | level, guard_reaction for blocks | Unknown | Unknown | Repeat one jab against guard, then attempt parry at each measured boundary and one frame outside. | Unknown chip and parry outcomes |
| Throws | [Throw boxes and paired capture](game.md#by-hand) | paired states | Unknown | Unknown | Vary spacing, then vary escape timing at fixed range. Track both actors through release. | Unknown reach, escape window and release states |
| Meters and forms | [Capture checklist](game.md#by-hand) | Unknown | Unknown | Unknown | For each Super Art compare gauge changes on hit, block, miss, taking damage, EX use, Super activation and round change. | Unknown selection effects, meter changes and form applicability |
| Movement and recovery | [MAME frame advance](https://docs.mamedev.org/usingmame/defaultkeys.html) | movement_lists, air_reaction | Unknown | Unknown | From a fixed ground mark, record idle and walk, then track a launched defender through wake-up. | Unknown travel and recovery timing |
| Stage and match rules | [Japan 990512 setup](game.md#which-release) | Unknown | Unknown | Unknown | Repeat the launcher near a stage edge. Record round endings at health depletion and timeout. | Unknown boundary behaviour and round results |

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


## Order of work and open points

Resolve each question before relying on the affected step. Keep local paths, setup records and captures private.

| Open question | Affected step | Evidence needed |
|---|---|---|
| Which local setup and fighter are in use? | Reproduce captures | Private record of local path, emulator versions, set and owner-selected fighter per [release guide](game.md#which-release). |
| What is the source timebase? | Convert pose holds to 60 fps | Revision-specific frame counts over a known duration and matching [frame-advance captures](game.md#by-hand). |
| Which moves are covered and how are frames counted? | Transcribe timing and boxes | Match each [fighter JSON record](https://github.com/Grouflon/3rd_training_lua/tree/master/data/sfiii3nr1/framedata) to a numbered replay showing startup, active frames, hitstop, recovery and both actors’ first actionable frames. |
| Which cancels and throw pairs are documented? | Complete move specs | [Paired replays](game.md#by-hand) showing accepted and rejected follow-ups on hit, block and parry, plus both throw actors through release. |
| What do the six attacks do, and what are the life and parry values? | Configure controls, damage and defence | [Input and outcome logs](game.md#by-hand) for each button, starting health, health changes and parry boundary trials. |
| How do Super Art selection and meter work? | Configure resources | [Matching revision](game.md#which-release) selection records and before-and-after meter readings for gain, spending, cap and round reset. |
| What limits juggling and recovery? | Reaction routes | Repeat launches at center and edge, vary follow-up count and tech direction, log first free frame and landing position. |
| Which match options apply? | Stage and round settings | Capture settings, clock ticks and results for KO, double KO, unequal and tied timeouts, rematch and training resets. |
| Which additional rules apply? | Defence, throws and stage | Check guard gauge, crush and break, air, command, hit and rear throws, ledges, hazards, ring out and team options against menus and paired trials. Record explicit exclusions only with evidence. |
