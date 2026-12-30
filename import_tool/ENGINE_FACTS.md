# FightingEngine 0.1.0: facts for the import tool

Source: the documentation shipped with the install, at `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0`:
- `Manual\FightingEngine-Manual.html` (the manual; article ids in brackets below)
- `SDK\Documentation\en\guide\*.md` and `creator-kit.md` (the same guides as plain text; file names in brackets)
- `SDK\Templates\roster.json`, `scene.json`
- `Runtime\engine\languages\en.json` (UI strings, Korean with English translations)

Not checked: the online copy at https://fightingengine.com/docs/index.html. Facts marked **Not documented** need the engine itself or a test in the game.

Legend: **Confirmed** = stated in the docs. **Partly** = docs give part of the answer. **Not documented** = no answer in the shipped docs.

## Screenpack and title screen
- **Confirmed.** A screenpack defines the title screen, character select, versus screen, pause menu and fight HUD [05-screenpack].
- **Confirmed.** The screenpack is chosen when a match pack is exported: File > Export Match Pack > Screenpack > Change, then select `screenpack.json` [05-screenpack, creator-kit]. Every exported pack uses `Screenpacks/Default` unless changed that way.
- **Partly.** How the installed game (not a pack) chooses a screenpack: **Not documented**. Test in the game.
- **Confirmed.** A custom screenpack: copy `Screenpacks/Default`, rename it, set `name` in `screenpack.json` and `info.name` in `system.json`, keep the licence files [05-screenpack].
- **Partly.** Title logo: the title screen has no logo key. It is built from image and text elements in `system.json` `screens.title`; the text element reads "FIGHTING ENGINE" [system.json]. The docs do not name a logo element. Adding an image to the title screen is possible from the file format, but the docs do not describe it.

## Health bars and screenpack files
- **Confirmed.** `fight.json` holds health bars, round indicators, combos, resource gauges and textures [05-screenpack].
- **Confirmed.** To replace a health bar image: check its `file` under `textures`; start with an image of the same size [05-screenpack, "Adjust the health bars"]. Default value of `damage.low` is 0.25; setting it to 0.5 is the docs' example for a test.
- **Confirmed.** Keep the default and any linked files inside the copy. A pack that inherits another folder through `extends` cannot be exported [05-screenpack].

## Gauges (resource bars)
- **Confirmed.** Gauges are created per character in Character > Advanced > Character Code; new gauges default to max 100 and start at 0 [14-resources].
- **Confirmed.** A gauge may need a bar style before it appears on the HUD. Bar style > Custom sets placement; drag the bar in Layout; Mirror off to place both sides [14-resources, 01-state-lab].
- **Partly.** Where the placement is written: the docs say it is set in the editor, not which file holds it. The `gauges` section in `fight.json` holds the screenpack's gauge layout. Whether bar style writes there is **Not documented**.
- Gauge settings (max, start, gain per hit) are in the character, not the screenpack [14-resources].

## Combo counter
- **Partly.** `fight.json` `combo` has `min_hits` (2), `frames` (100), `kind` with `x`, `y`, `frames`, `font` and the callout images (192 x 33). The docs do not describe these keys. The values are from the default file and should be tested.
- **Confirmed.** Combo hit count is readable in scripts as `combo.hits` [12-triggers]. This is for scripts, not the screenpack.

## Round rules and match setup
- **Confirmed.** `roster.json` `match.rounds` and `scene.json` `rounds` hold: `wins_required` (2), `ready_frames` (60), `time_limit_frames` (3600), `result_frames` (300), `result_motion` (true), `intro_frames` (176). Both files are in the SDK template with the same values [SDK\Templates].
- **Confirmed.** The values are frames. The docs say durations are counted in frames and that the timeline's 1F equals `frame = 0` [01-state-lab, 08-objects].
- **Confirmed online.** 60 frames per second: the online index page says the engine runs at 60 fps (see "Online docs" below). A timed test in the game would still be a good check.
- **Confirmed.** `match.spawn_distance` (1.5) is in `roster.json` and `scene.json` `actors` positions (-0.75 and 0.75, which add to 1.5) [SDK\Templates]. The docs give no allowed range. **Not documented.**
- **Confirmed.** `scene.json` also holds `arena` (half_x, half_z, floor_height, outline) and `combat_packages`. These are for the first match setup; the tool should not edit them in version 1 beyond what the rules panel needs.
- **Confirmed.** Camera for a match: "Set the match camera in the Test menu" [09-timeline]. The option list for `match.camera` ("pair" is the default) is **Not documented**.

## Fighters, roster and forms
- **Confirmed.** A roster fighter entry has `name`, `game`, `character` (`fighter.json`), `combat` (`character.fedef`), `portrait`, `portrait_large`, and `forms` [SDK\Templates\roster.json].
- **Partly.** Minimum files for a fighter: the docs list `character.fedef`, `fighter.json` and the portraits as the roster references them. Other files the engine needs to load a fighter are **Not documented**.
- **Confirmed.** A form is a field of moves, links and conditions; gauges carry over a form change [KNOWLEDGE.md, 12-triggers "Form"]. A character's forms are listed in the roster entry and in `scene.json` `actors` `forms` (e.g. `"blaze": 1`) [SDK\Templates].
- **Not documented.** Whether a form can be chosen on the character select screen. The docs show it only in the first match.
- **Not documented.** Costumes. The docs say nothing about costume selection.

## Stages
- **Confirmed.** Stage folder: import from Blender or GLB makes a new folder with `stage.json` [21-blender-stages]. The walls and both start points (`spawn_1`, `spawn_2`) must be present; a single start point is an error [21-blender-stages].
- **Confirmed.** Stage list: a stage goes into the game by adding its `stage.json` when you export a match pack; the pack lists stages in `roster.json` and keeps them in `Stages/Roster/` [04-match-pack].
- **Partly.** The exact `stages` entry format in `roster.json`: the template has an empty list [SDK\Templates\roster.json]. The fields are **Not documented**.
- **Confirmed.** The starting stage is set with `scene.json` `stage_model` [SDK\Templates\scene.json].
- **Confirmed.** Stage scenery imported from Blender is scenery only; animated stages and skinned figures do not come over [21-blender-stages, 22-known-issues].

## Controls: keyboard
- **Correction (2026-12-27).** The engine's own defaults, `Runtime\engine\data\keyboard-controls.json`, map each key to a list of slots: `"D": [1, 2]`, `"C": [3, 4]`, and slot 1 is reached from `A`, `Q` and `E`. So a key may map to several slots (a chord), and a slot may have several keys. The import tool must not reject either case as a duplicate. PLAN.md's Controls row is updated to match.
- **Engine default file.** `Runtime\engine\data\default-fighter.json` sets `"controls": "controls.json"` for the default fighter. `common.json` (schema 6) holds the default moves and `health: 200` for the engine's base fighter.
- **Confirmed.** `controls.json` (install root) maps keyboard keys to button slots (numbers 1 to 16). The docs use the same slots: button 14 is `H` on the default keyboard, and button 5 is `C` [01-state-lab, first-trial]. So the numbers are the button slots the moves use.
- **Confirmed.** Directions in the docs are numpad notation relative to the opponent (5 is neutral). The direction keys (`UP`, `DOWN`, `LEFT`, `RIGHT`) are in `controls.json` [02-character].
- **Confirmed.** "The sheet assigns names to button slots. The controller profile assigns keys to those slots." [02-character] This matches the design: the slot numbers are fixed in the character; the profile only changes keys.
- **Partly.** Accepted key names: the engine's UI accepts "a letter, number, symbol, arrow, Space, or numpad key" (en.json). The full list of names as written in `controls.json` is **Not documented**.
- **Not documented.** Two keyboards, or a second keyboard set for player 2. Still open.

## Controls: gamepads
- **Confirmed (UI strings).** Gamepads use Windows XInput slot numbers. Pads are chosen per side: "Player-side gamepad" and "Opponent-side gamepad"; the same pad may not serve both sides; a shared button mapping for both pads is an option (en.json). Gamepad Buttons: one pad button can send one or more engine buttons; clear all selections to disable a pad button.
- **Confirmed (UI strings).** Per-character controller and keyboard assignment, with "1P Controller" and "2P Controller" (en.json).
- **Confirmed (UI strings).** A controller test exists: "Controller Test" (en.json).
- **Confirmed (saved file).** `player-controls.json` schema 1: `pads` (two entries, "auto") and `layouts` by character with an `xinput` map. See PLAN.md section 3.
- **Not documented.** The full list of accepted pad button names and move names; the meaning of `"auto"`; the fallback for a character with no layout; whether the game must restart. The en.json strings say "Per-gamepad button mapping is supported in the latest engine build" (en.json), so older builds may differ. Check the installed build version before writing this file.

## Roster duplicate
- **Finding.** The shipped template `SDK\Templates\roster.json` also lists `FightMan` twice, with the same entry. The manual says "A mirror match lists the fighter once" [04-match-pack]. So the duplicate may come from the template, not from a user error.
- **Decision (user, 2026-12-27).** Intentional by the developer. Not fixed, and not an open item.

## Online docs (fightingengine.com/docs, engine 0.1.0)
Read through a web-fetch subagent on 2026-12-27: index, screenpack, export, stages, character, files, known-issues, key-settings, blender-stages and media pages. Not yet checked line by line against the pages; verify before relying on any item.
- **Version.** "This manual is for version 0.1.0." Online play is off in 0.1.0; importing motions is beta.
- **Frame rate: confirmed.** The index page says the engine runs at 60 frames per second. This settles the round-value unit.
- **Screenpack.** Required screens: title, options, select, vs, pause. Character select can use `grid.pick_stage` to pick among multiple stages. Health bar keys match the local file. Still missing: title logo fields, combo counter fields, gauge keys, and other select-screen keys.
- **Conflict: default screenpack.** The export page says the default is NIGHT SKY; the screenpack page says every export uses `Screenpacks/Default`. Both name the same pack in the shipped install, but the docs disagree on the wording. Confirm in the game.
- **Match packs.** `roster.json` sits at the pack root and references other files by path. Stage entries are chosen as `stage.json` under "Starting stage" or the available-stages list. Still missing: `roster.json` field names, stage entry fields, count limits.
- **Stages.** Editor keys: 3 (Wall), 4 (Boundary), 8 and 9 (Place 1P, Place 2P). Start points must lie inside the outline and away from walls. Blender guides: `ring`, `wall_*`, `spawn_1`, `spawn_2`, floor at height 0. Still missing: `stage.json` field names and coordinate fields.
- **Fighters.** Folder layout matches the local install. `character.fedef` sections: `[Data]` health and neutral_guard; `[Skeleton]` root_bone and root_motion; `[Movement]` idle; `[Input]` button_names and guard_button; `[Files]`. Still missing: forms, costumes, and a list of mandatory files.
- **Controls.** Default FightMan keys: Q (Punch), R (Kick), A, S, Z, X, C, F, D, V, G, W, H, T, Y; arrows for movement. Rebinding is done in "Controls" in the game, or "Controller Settings" in the editor. Still missing: `controls.json` key names, gamepad button names, player 2 controls, the `auto` pad setting, and whether a restart is needed.
- **Round rules, camera, music, caps.** Round rules and `match.camera` are not answered. Music is not answered: the media page covers sound effects only (16-bit PCM WAV; fields `hit_sound`, `guard_sound`, `counter_sound`, `ko_sound`). Caps are not answered.
- **Not read:** the states, commands and triggers pages, and other linked pages.

### Engine's own schema files (`Runtime\engine\data\`, checked 2026-12-27)
- `combat-fields.json` lists the character-sheet field names: `gauges` (with `color`, `max`, `on_guard`, `on_guarded`, `on_hit`, `on_hurt`, `per_frame`, `start`), `combo` and `combo_spacing`, `round_start`, `round_end`, `round_camera`, `health`, `health_pools`, `button_names`, `guard_button`. These are per-character script hooks. They don't set the match rules (wins, timer), which stay in `roster.json` and `scene.json`.
- `combat-fields.json` has no HUD or screenpack fields for the combo counter, the title logo, or the gauge bar placement. Those stay unanswered.
- Round rules: the values are in `roster.json` and `scene.json`; no separate schema was found in `data\`.
- Still unanswered after the docs and the data folder: title logo key, combo counter display keys, gauge bar placement file, pad button names, `auto`, pad fallback, restart need, `match.camera` options, music fields, caps.

### Second and third online passes (2026-12-27)
Pages read: states, commands, triggers, files, screenpack, export, character, stages, media, key-settings, combos, gauges, install, editor, mugen, troubleshooting, script-index, known-issues. Not read: controllers, timeline, index's linked pages beyond these.
- **Title logo:** not answered. The title screen is a `screens.title` entry in `system.json`; no logo key is named.
- **Combo counter display:** not answered. `combos.html` covers damage scaling only (`by_hit`, `after_bounce`, `after_wall`, `preserve_juggle`), not the HUD.
- **Gauge bar style:** the Bar style code (pasted into **Bar style > Code**) uses `localcoord`, `level.value`, `p1.pos` / `p2.pos` (X and Y from the top left), `p1.range.x`, `bg0`/`bg1`/`bg2`, `mid`, `front`, `frame`, `offset`, `size`, `scale`, `facing`, `color`, `counter.mode` (`none`, `level`, `value`, `percent`), `counter.align`, `level1.snd` to `level9.snd`, `p1.front.anim`. Not stated: which file stores these. Gauge data itself: `max` (100), `start` (0), `per_frame`, `on_hit`, `on_guard`, `on_hurt`, `on_guarded`, `color`.
- **Gauge image caps:** each fighter supports 16 custom bars; each bar up to 64 images totalling 262,144 pixels; up to 64 frames per layer.
- **Gamepad:** not answered. The key-settings page says to set up a controller in **Controls** (game) or **Controller Settings** (editor), with no format details.
- **controls.json location:** partly answered. The export page lists `controls.json` ("Input bindings") as part of an exported pack, beside `roster.json`. Not stated: which copy the game reads (pack or install folder). The install page's "What gets installed" table does not list it.
- **Round rules, match.camera, music, caps:** not answered. Round units: frames (60 per second). Music is not covered: the media page is sound effects only (`bank.json`, `wav`, `gain`, `pitch`, 16-bit PCM WAV; move fields `hit_sound`, `guard_sound`, `counter_sound`, `ko_sound`).
- **Not fetched:** `controllers.html`, `timeline.html`, `commands.html` (button-values section), `index.html`'s section list, `stages.html` (already read via the earlier pass).

## Summary of gaps for Phase 0

## Summary of gaps for Phase 0
- Installed game's screenpack choice (item 1).
- Title logo element (item 2) — the docs name no logo key.
- Combo keys beyond the default file (item 3).
- Stage entry format in `roster.json` (item 4).
- Full minimum file list for a fighter (item 5).
- Round unit confirmed by test; spawn distance range (item 8).
- Key names, two-player keyboard, restart need (item 9).
- Pad names, `"auto"`, fallback, restart (item 10).
- Camera options, music, caps, costumes, select-screen forms — not documented.
