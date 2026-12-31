# sfIII (Street Fighter III: 3rd Strike) fighter research

The user-facing shorthand is **sfIII**. The directory `games/street_fighter_3_third_strike/` remains the compatibility path for existing recipes and tools.

Sources checked 2026-12-30. This is a source review. No game, emulator or export was tested.

## Extraction status

The [route card](route.json) leaves the input unknown. The observation tools below
require working emulator setups. No single source file has been shown to produce
a fighter. First record the same jab on both setups for the revision below and
compare pose timing against the overlay. Even a match would verify only the
observation method. The separate rig and manual pose transfer still need testing.

## Which release?

Use one arcade revision throughout. The [MAME CPS-3 driver](https://github.com/mamedev/mame/blob/master/src/mame/capcom/cps3.cpp) identifies `sfiii3nr1` as Japan 990512, NO CD. [Grouflon's training script](https://github.com/Grouflon/3rd_training_lua) targets Japan 990512 on Fightcade and keeps a separate data directory for that set. Do not mix observations with another revision, a console port or 4rd Strike. Record the local path, emulator version and fighter chosen by the owner. These are unknown. See [system mechanics](system_mechanics.md) for rule checks and the evidence still needed.

## What the tools read

| Evidence | Tool and format | Limits |
|---|---|---|
| Rendered poses, hands, face and palette | [MAME](https://github.com/mamedev/mame) (GPL-2.0 or later overall) runs the arcade set. [F12 snapshot](https://docs.mamedev.org/usingmame/defaultkeys.html) writes a [PNG](https://github.com/mamedev/mame/blob/master/src/emu/video.cpp). | Full screen, including background and occlusion. No isolated sprite layers, weights, skeleton or 3D motion. No standalone raw sprite or sound bank reader verified here. |
| Motion timing, movement and collision observations | [Training Lua recorder](https://github.com/Grouflon/3rd_training_lua/blob/master/src/framedata.lua) and [per-fighter JSON](https://github.com/Grouflon/3rd_training_lua/tree/master/data/sfiii3nr1/framedata) | No reuse licence identified for script or tables. Treat as references only. Coverage and timing convention need checking per move. |
| Inputs, hit, hurt and throw boxes, damage and frame advantage | [Training README and changelog](https://github.com/Grouflon/3rd_training_lua#readme) describe live overlays and replay tools for Fightcade's FBNeo | No complete cancel graph, throw pair or ready-to-build move spec established. The Lua instructions apply to FBNeo, not MAME. |

## By hand

1. Use an already working, owned setup. Keep all local files and captures private. Stop if access requires protected data handling; any authorized access step remains local to the owner's setup.
2. Capture a stationary one-on-one scene. Pause and advance one frame at a time using the [MAME controls](https://docs.mamedev.org/usingmame/defaultkeys.html). For idle, walk, jab and launcher, log frame number, facing, ground line, foot position, pose changes and repeated frames. Track camera scroll separately. Save a PNG per distinct pose and record hold lengths. Mark hidden joints unknown.
3. In the matching Fightcade build, load `3rd_training.lua` via Game → Lua Scripting → New Lua Script Window. Use Basic video without scanlines per the README. Replay the same inputs with boxes visible. Align runs by first action frame. Log box type and corners relative to the grounded origin, with forward and up positive. Check both facings. Record startup to first active frame explicitly, hitstop, recovery, health change and first available follow-up on hit, block and parry. For throws log both actors through release.
4. Follow the Donald pose method (`characters/donald/plan.md`, private roster) on a separately made rig. Calibrate pixels to body height for this fighter. Pose hands and face manually, hold each pose for its measured duration and separate travel from limb motion. No native bone axes, root or helper bones apply. The pipeline has no CPS-3 reader, automatic PNG-to-rig step or importer for this Lua JSON.
5. Verify source timebase before mapping to [60 fps clips](../../02_normalize/CONTRACT.md). Transcribe the two attacks and boxes into the [spec](../../_shared/spec_format.md) with inclusive frames starting at 1. Check all six attacks (LP/MP/HP and LK/MK/HK), life, parry windows, Super Art selection and meter against the chosen revision before generalizing. Exact values remain unknown. Compare the [four clips in the editor](../../_shared/new_character.md) with the recorded poses, reach and timing.
