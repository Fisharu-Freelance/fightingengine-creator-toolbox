# FightingEngine 0.1.0: what can be customised

Source: installed game folder `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0`, the manual (`Manual\FightingEngine-Manual.html`), and the default screenpack `Screenpacks\Default`. State 2026-12-27.

Tags: **V1** = in the first version (PLAN.md section 1). **Later** = candidate for a later phase. **Engine** = needs the editor or a script, not just a file swap, so it is probably out of scope for the tool.

## A. Roster content

| Item | Where | What the tool could do | Tag |
|---|---|---|---|
| Fighters | `roster.json` `fighters`, `Characters\<name>\` | Add a built fighter, set its display name, portrait, large portrait, and forms (e.g. a transformation) | V1 |
| Fighter portraits | `portraits\portrait.png`, `portrait_large.png` | Replace per fighter | V1 (with fighter) |
| Stages | `roster.json` `stages` (empty now), `Stages\<name>\stage.json` | Add a stage folder to the list; choose order | V1 |
| Stage start points, walls | `stage.json` `player_start`, `arena`, `ring` | Only via the editor's stage import. Not editable by hand | Engine |
| Alternate forms | `roster.json` `forms`, `scene.json` `forms` | Add a form for a fighter, e.g. "blaze" | Later |
| Costumes / colour variants | Character `textures\` | Replace the texture set. Not verified that the roster can select a costume | Later (verify) |
| Match lineup (who fights whom, which stage) | `scene.json` (first match) | Change the opening match: fighters, stage, spawn positions, facing | Later |

## B. Presentation (screenpack)

| Item | Where | What the tool could do | Tag |
|---|---|---|---|
| Title logo | Screenpack `system.json` `screens.title` (image and text elements) | Replace the logo image. The title is currently text ("FIGHTING ENGINE") plus `sky.png`, `snow-*.png`, `menu-panel.png`, `menu-band.png`. The logo is not yet a single named image; confirm which element to swap | V1 |
| Title background | `sky.png`, `snow-0.png`, `snow-1.png` in the title screen | Replace the backdrop layers, and their scroll speeds (`velocity`) | Later |
| Menu colours (palette) | `system.json` `palette` | Change text, selection, panel, player 1 and 2 colours, accent | Later (easy; a colour picker would make it fun) |
| Fade in/out speed and colour | `system.json` `fade` | Frames and colour | Later |
| Fonts | `system.json` `files.fonts` (TTF, sizes) | Replace the TTF and size for heading, text, display, banner, clock, number, plate | Later |
| Menu screens | `system.json` `screens`: title, options, select, vs, pause, practice, command list, load error, stage select, controls, loading, training | Each screen's layout is data. Editing is possible but complex; risky for non-technical users | Engine-level, later |
| Character select look | `screens.select` (portraits, panels, text) | Replace panel and cursor images (`menu-p1-on`, `menu-p2-on`, `menu-cell`, etc.) | Later |
| VS screen animation | `system.json` `animations.vs` | Replace `menu-vs.png`, or change its timing | Later |
| Round / result banners | `screenpack` images: `ready`, `fight`, `ko`, `double-ko`, `time-up`, `ring-out`, `perfect`, `win-on`, `win-off`, `lost` | Replace each banner | Later |
| Menu sounds | `system.json` `files.sounds` (`move`, `confirm`, `back`) | Replace the three sound effects | Later |
| Music | `system.json` `music` (currently `{}`) | Add menu music. The slot exists but the default is empty; verify it plays | Later (verify) |
| Screen slide speed | `system.json` `slide` (frames) | Change how fast menus slide | Later |
| Licence and credits | `LICENSE.txt`, `NOTICE.txt` | Must be kept when a screenpack is copied (the manual requires it) | V1 (copy rule) |

## C. Fight HUD (screenpack `fight.json`)

| Item | Where | What the tool could do | Tag |
|---|---|---|---|
| Health bar images | `textures.health`, `lost`, `empty` (4x15 PNG) | Replace the bar and the lost-health trail | V1 |
| Health bar size and place | `fill_pixels`, `bar_height`, `sides` (x, y, mirror), `mugen_layers` | Change bar length, height, position for each player | Later |
| Low and critical health thresholds | `damage.low` (0.25), `damage.critical` (0.1) | Set the thresholds and their flashing time (`low_frames`, `critical_frames`) | V1 (threshold control on the health panel) |
| Damage trail | `damage.trail_delay`, `trail_full_frames`, `trail_divisor`, `refill_pixels_per_frame` | Change how fast the trail falls and refills | Later |
| Hit shake | `damage.shake` (x, y keyframes) | Make the bar shake more or less, or turn it off | Later |
| Gauge bars | `textures.gauge`, `gauge-fill` (4x6 PNG); `gauges` (x, width, height, spacing, bottom) | Replace gauge images; move or resize them | V1 (images); placement later |
| Combo counter | `combo.kind` (x, y, frames, font), `textures.callout_counter`, `callout_punish` (192x33 PNG), `combo.min_hits` (2), `combo.frames` (100) | Replace the callout images, move them, set the minimum hits to show and how long they stay | V1 (images and position) |
| Round text | `round_text` (false) | Turn on or off round text | Later |
| Caps | `caps` (empty) | Probably limits on a meter. Not verified | Later (verify) |
| Round banners on HUD | The `hud` screen (banners listed in B) | As in B | Later |

## D. Fighter resources and combat (editor or scripting)

| Item | Where | Tag |
|---|---|---|
| Custom gauges (e.g. a "charge" meter with max, start, gain per hit, colour) | Character settings `gauges` (editor: Character > Advanced > Character Code) | Engine |
| Status effects (poison, tint, slow motion) | Advanced state script | Engine |
| Summons and projectiles | Editor timeline (Summon, Projectile tracks) | Engine |
| Reactions and hit animations | Character `reactions\` | Engine |
| Input commands and button mapping | Editor (Moves > Advanced > Commands) | Engine |
| Move list, frames, hitboxes | Character `states\`, `attacks\` | Engine |

## E. Match rules and feel

| Item | Where | What the tool could do | Tag |
|---|---|---|---|
| Round rules: rounds to win, ready time, time limit, result time | `roster.json` `match.rounds`, `scene.json` `rounds` | Set best-of, round timer length, intro length. Values are frames at 60 fps | V1 (added by user) |
| Spawn distance | `roster.json` `match.spawn_distance` (1.5) | Starting gap | V1 (with match rules) |
| Camera | `game-style.json` `match.camera` ("pair") | Choose the camera mode (verify options) | Later |
| Movement feel per player | `game-style.json` `players`: `walk_speed`, `run_speed`, `jump_speed`, `gravity`, `jump`, `aim`, `lock`, `strike`, `dash`, `preset`, `mode`, `attack`, `guard` | Tune walk, run, jump and gravity per player. A "fun" slider page. Note: the manual says keep the original feel (see AGENTS.md defaults) | Later (warn users; keep stock values as default) |
| Button layout (keyboard) | `controls.json` (install folder) | Rebind keyboard keys. Per-player support to be confirmed (PLAN.md Phase 0 item 9) | V1 (added by user) |
| Gamepad layout | `player-controls.json` (user profile, per character, two pad slots) | Rebind pad buttons per character; choose the pad for each side | V1 (added by user) |

## F. Stage scenery and look (editor or stage folder)

| Item | Where | Tag |
|---|---|---|
| Background colour, ambient light, directional lights | `stage.json` `environment` | Later (verify the light values are safe to edit) |
| Shadows (on/off, direction, strength, extent) | `stage.json` `environment.shadows` | Later |
| Scenery meshes and materials | `Stages\<name>\assets`, `materials\` | Only as stage files |
| Scripted scenery | `Stages\<name>\plugins\*.fes` | Engine |
| Stage motions (moving scenery) | `stage.json` `motions` | Engine |

## G. Things that are not customisable in 0.1.0 (from the manual)

- Online play is turned off.
- The installer is not signed, so Windows warns.
- Blender lights import too bright and must be hidden first.

## Suggested order after version 1

1. Menu colour palette (B): one colour picker, instant visible change.
2. Combo counter and health bar placement (C): extends V1 with positions.
5. Menu sounds and music (B): replace WAV and music files.
6. Alternate forms and costumes (A): needs verification of how the roster selects them.
7. Fonts and title backdrop (B).
8. Movement feel (E): fun, but keep stock values as default.

## Items to verify before they are promised to a user

- Which element in `screens.title` is the logo (V1 depends on it).
- Whether `music` plays when filled in.
- The options for `match.camera`.
- The allowed ranges for round values and spawn distance, and the unit of the time values (PLAN.md Phase 0 item 8).
- Which key names the engine accepts, and whether `controls.json` supports two players (PLAN.md Phase 0 item 9).
- The gamepad button and move names the engine accepts, the meaning of `pads`, and the fallback for a character with no layout (PLAN.md Phase 0 item 10).
- Whether the roster can select a costume or a form for the select screen.
- What `caps` controls.
