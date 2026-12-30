# sfIII (Street Fighter III: 3rd Strike): the game's rules, and how to build them

[Source guide](game.md) | [Reusable mechanics](../../_shared/mechanics_catalogue.md) | [Blueprint review gate](../../_shared/game_blueprints.md#review-gate)

**Proposed editor check (unrun).** On the revision in the source guide, save an FBNeo input replay for a successful parry and a failed attempt with only the input timing changed. Record the input and contact frames for each trial. Reproduce both timings in the editor and compare the resulting states.

Fill this in before the first character is built. Goal: the original rules as closely as FightingEngine allows. Don't take over another game's rules.
Look in the game's own files first (menu and help texts, tables, scripts), then in guides. Example: `games/bloody_roar_extreme/system_mechanics.md`.

Give every rule its numbers and its source, and say what was only tried in the simulator. "Open" is a valid answer; a guess is not.

## Controls

The [capture guide](game.md#by-hand) lists LP, MP, HP, LK, MK and HK for verification. Directional inputs, simultaneous presses and input leniency are unknown.

## Move data

Record startup to first active frame, active frames, hitstop, recovery, advantage and cancel windows per move. Source timing conventions are unknown. The [spec](../../_shared/spec_format.md) uses inclusive frames starting at 1. Verify the source timebase before converting to [60 fps clips](../../02_normalize/CONTRACT.md).

## Health, damage and stun

Full health, damage formula, combo scaling, counter-hit effects, hitstun, blockstun and health recovery are unknown.

## Guard and parries

Guard input and levels, chip damage, guard breaks, parry windows and dodge options are unknown.

## Throws

Range, startup, escape inputs and windows, and invulnerability are unknown.

## Meters and forms

Super Art selection, starting meter, gain, loss, costs, caps, round resets and whether forms apply are unknown.

## Movement, falling and recovery

Steps, runs, jumps, launcher reactions, juggle limits, air recovery and wake-up options are unknown.

## Stage and match rules

Wall behaviour, ring-outs, rounds, clock and win conditions are unknown.

## How to build each rule in FightingEngine

Use [Japan 990512 NO CD](game.md#which-release) throughout. Sources below identify where to look for evidence. Tests are proposed. Engine support and prior test results are unknown. Compare editor results with the same recorded inputs and conditions once expectations are established.

| Rule | Source | Engine setting | Destination path | Status | Test | Expected outcome |
|---|---|---|---|---|---|---|
| Controls | [FBNeo input overlay](https://github.com/Grouflon/3rd_training_lua#readme) | Unknown | Unknown | Unknown | From idle, tap each attack separately in both facings. | Unknown action per input |
| Move data | [Training recorder](https://github.com/Grouflon/3rd_training_lua/blob/master/src/framedata.lua) and [fighter tables](https://github.com/Grouflon/3rd_training_lua/tree/master/data/sfiii3nr1/framedata) | Unknown | Unknown | Unknown | Replay jab and launcher on hit and block. Shift the follow-up by one frame per trial. | Unknown active frames, advantage and cancel limits |
| Health, damage and stun | [FBNeo overlays](game.md#what-the-tools-read) | Unknown | Unknown | Unknown | From the same health, compare a jab alone and after a prior hit. Record health, stun and first actionable frame. | Unknown changes and recovery frames |
| Guard and parries | [Replay procedure](game.md#by-hand) | Unknown | Unknown | Unknown | Repeat one jab against guard, then attempt parry at each measured boundary and one frame outside. | Unknown chip and parry outcomes |
| Throws | [Throw boxes and paired capture](game.md#by-hand) | Unknown | Unknown | Unknown | Vary spacing, then vary escape timing at fixed range. Track both actors through release. | Unknown reach, escape window and release states |
| Meters and forms | [Capture checklist](game.md#by-hand) | Unknown | Unknown | Unknown | Record Super Art selection and meter before and after a hit, expenditure and round transition. | Unknown selection effects, meter changes and form applicability |
| Movement and recovery | [MAME frame advance](https://docs.mamedev.org/usingmame/defaultkeys.html) | Unknown | Unknown | Unknown | From a fixed ground mark, record idle and walk, then track a launched defender through wake-up. | Unknown travel and recovery timing |
| Stage and match rules | [Japan 990512 setup](game.md#which-release) | Unknown | Unknown | Unknown | Repeat the launcher near a stage edge. Record round endings at health depletion and timeout. | Unknown boundary behaviour and round results |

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