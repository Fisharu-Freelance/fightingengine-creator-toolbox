# FightingEngine Import Tool: plan for the coding sub-agent

State: 2026-12-27. Written for a coding sub-agent that starts from zero. Read `AGENTS.md` and `_shared/code_map.md` first. Do the Phase 0 investigation before writing any code.

## 1. Goal

A small Windows program that a person with little technical knowledge can use to add to the installed FightingEngine (the game, not the editor):

1. **Characters**: fighters already built and exported (a folder), placed on the character select screen.
2. **Stages**: stage folders, added to the stage list.
3. **Title logo**: replace the title screen's logo image.
4. **Health bars**: replace the bar images and/or change the thresholds.
5. **Gauges**: replace the gauge images.
6. **Combo counter**: replace the combo callout images (counter and punish) and their position.
7. **Match rules**: rounds to win, round timer, ready, intro and result times, spawn distance.
8. **Controls**: rebind the keyboard keys and the gamepad buttons for each direction and button, for player 1 and player 2 (gamepads), per character where the engine stores it that way.

Each item is one panel with a **Add** button (file or folder picker), the accepted file types written out in plain words, a list of what is installed, **Remove** and **Restore default**. Any error shows: what went wrong, in plain words, and what to try next.

The program does not create fighters, stages or art. It only imports work that someone already made and that meets the minimum specification in section 5.

## 2. Non-goals (first version)

- No game files or access credentials in this repository (`.gitignore` already covers game assets). Extraction and decryption, when needed, happen locally with user-authorized material.
- No editing of fighter moves, states or stage geometry. Import only.
- No online features (0.1.0 has none).
- No installer that downloads anything. The user supplies the files.

## 3. Facts already verified (do not re-derive; re-check the file if it matters)

Installed game: `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0` (the pipeline's `FE_DIR` default). Contains `Game.exe`, `Editor.exe`, `roster.json`, `scene.json`, `controls.json`, `game-style.json`, `Characters\`, `Stages\`, `Screenpacks\`, `Runtime\`.

- `roster.json` lists `fighters` (each with `name`, `game`, `character`, `combat`, `portrait`, `portrait_large`, optional `forms`) and `stages` (currently empty). Character select is driven by this file. Note: the installed `roster.json` lists `FightMan` **twice**. Check whether that is a bug before the tool writes to it; the manual says a mirror match lists the fighter once.
- Installed `Stages\TrappedUnderIce\` holds `stage.json`, `assets\`, `materials\`. Stage folder format comes from the editor's stage import (manual article `21-blender-stages`): a stage is valid when `stage.json` loads, and the walls and two start points (`spawn_1`, `spawn_2`) are present.
- Screenpack folder `Screenpacks\Default\` (name inside is "NIGHT SKY"): `screenpack.json` (`format` = `fightingengine.screenpack`, `version` = 1, `name`, `license`), `system.json` (schema 1; `info.name`, `info.localcoord` 1280x720; `files.fonts`; screens; references to images, sounds and animations), `fight.json` (schema 1; health bars, round indicators, combo, gauges, textures), `LICENSE.txt`, `NOTICE.txt`, PNG images, WAV sounds, TTF fonts in `fonts\`.
- `fight.json` facts: `fill_pixels` 508, `bar_height` 30, `damage.low` 0.25, `damage.critical` 0.1 (health bar thresholds). `textures.health`, `lost`, `empty` are 4x15 PNG; `gauge`, `gauge-fill` are 4x6 PNG; `callout_counter`, `callout_punish` are 192x33 PNG. `combo.kind` has `x`, `y`, `frames`, `font`. `gauges` has `x`, `width`, `height`, `spacing`, `bottom`. Texture sizes in the PNG must match the `width`/`height` in `fight.json`.
- Match packs (manual `04-match-pack`): a pack holds `roster.json`, `scene.json`, `controls.json`, `Characters\`, `Stages\Roster\` and `Screenpacks\Default\`. The engine can also play a pack with **File > Play Match Pack**. The tool may offer this as a second output later; it is not required for version 1.
- Fighter folder example: `Characters\FightMan\` contains `fighter.json`, `character.fedef`, `character.json`, `portraits\portrait.png`, `portraits\portrait_large.png`, `blaze.json` (a form), and folders `attacks\`, `audio\`, `states\`, `textures\`, `motion\`, `reactions\`, and others.

- Round values live in `roster.json` `match.rounds` (`wins_required` 2, `ready_frames` 60, `time_limit_frames` 3600, `result_frames` 300, `intro_frames` 176). `scene.json` repeats the same block. `match.spawn_distance` is 1.5 in `roster.json`. Values are frames; 60 per second is the working assumption.
- `controls.json` (install root, version 1) has `directions` (`up`, `down`, `left`, `right` mapped to key names `UP`, `DOWN`, `LEFT`, `RIGHT`) and `buttons` (key letters `A S Z X C D V F G Q W R H T Y` mapped to numbers 1 to 16). It holds one set only; nothing in it names a player.
- Gamepad settings are **not** in the install folder. They are in the user's profile: `%LOCALAPPDATA%\FightingEngine\0.1.0\FightingEngine\CreatorKit\player-controls.json` (schema 1). It has `pads` (two slots, each `"auto"` or a pad number), and `layouts`, keyed by character name, each with an `xinput` map from button names (`A`, `B`, `X`, `Y`, `LB`, `RB`, `LT`, `RT`, `LS`, `RS`, `BACK`, and others) to move names (for example `LP`, `RK`, `Dash`, `Step L`). Paul's saved layout is the example.
- The engine's language file (`Runtime\engine\languages\en.json`, Korean text with English translations) shows the gamepad features: **Choose Gamepads** for the player side and the opponent side, a rule that the two sides cannot use the same pad, a "use the same button mapping on both gamepads" option, **Gamepad Buttons** (each pad button can send one or more buttons), and a **Controller Test**. Pad numbers are Windows XInput slot numbers. Treat these as found in the strings, not yet tested in the game.

## 4. Things the sub-agent must find out first (Phase 0, read-only)

Write the answers to `import_tool/ENGINE_FACTS.md`, with the file and line where each fact was found. Do not guess.

1. **How the game picks its screenpack.** Look at `Runtime\runtime.json`, `game-style.json`, `roster.json` and the Game.exe behaviour from the manual. Does the installed game read `Screenpacks\Default` directly, or is a screenpack name stored somewhere? This decides whether "change the look" means editing `Default` (back it up) or adding a second screenpack and selecting it.
2. **Title logo key.** Find which `system.json` screen and which key holds the title logo image, its path, and its expected size.
3. **Combo counter.** Which key chooses counter or punish display, and where the x/y position is set (`fight.json` `combo`). Check whether the position is in `fight.json` only.
4. **Stage list.** How a stage is added to `roster.json` `stages` (fields required) and whether the game also needs `Stages\<name>\stage.json` in a particular place.
5. **Fighter minimum files.** From the engine's own loader or the manual (`02-character`, `first-trial`), list the files the engine needs to load a fighter, and the optional ones. Also check what `scene.json` needs, if anything, when a new fighter is added.
6. **Python runtime.** `python` is not on the PATH of the user's shell in this environment. Check how `pipeline.py` / `pipeline.cmd` run. Decide the language for the tool; a Python script packaged to a single `.exe` (for example PyInstaller) is the default, and the sub-agent should confirm it builds on this PC.
7. **The duplicate `FightMan` in `roster.json`.** Intentional by the developer. Not an open item; do not remove it.
8. **Round values.** Confirm the unit (frames at 60 per second) with the manual or the engine's loader, the allowed ranges, and which file wins if `roster.json` and `scene.json` disagree. The tool writes both files with the same values.
9. **Controls.** Confirm: (a) which key names the engine accepts; (b) whether the numbers 1 to 16 are the button numbers the moves use, so the tool can label actions; (c) whether `controls.json` at the install root is the one the game reads, or only the one inside a match pack; (d) whether one set of keys can serve two players, or whether the engine has a second file; (e) whether a change needs a restart. If per-player keys are not supported, report it and build the panel for one set only.
10. **Gamepad mapping.** Confirm: (a) the complete list of button names the engine accepts in the `xinput` map, and of move names, from the engine's data or its Gamepad Buttons window, not from memory; (b) what the `pads` values mean (`"auto"`, pad numbers) and what the engine does when a saved pad number is not connected; (c) how the engine chooses a layout for a character with no saved entry (default, or error); (d) whether the engine reads `player-controls.json` only at start-up; (e) whether the game must be closed while the file is written. Then write the gamepad table in the Controls panel to match what is confirmed. Report anything that cannot be confirmed.

If a fact cannot be found in the files or manual, write it under "Open" in `ENGINE_FACTS.md`, not as a guess.

## 5. Minimum specification (the "meets the spec" rules)

The program checks these before it copies anything. Each rule has an error text (section 7).

| Item | Accepted input | Minimum to pass |
|---|---|---|
| Character | A folder | `fighter.json`, `character.fedef`, `portraits\portrait.png`, `portraits\portrait_large.png`. Everything the engine needs per Phase 0 item 5. Name is unique in `roster.json`. |
| Stage | A folder | `stage.json` and its assets. Walls and both start points present (per the editor's stage rules). Name is unique. |
| Title logo | One PNG | PNG, fits the title screen size from Phase 0 item 2. |
| Health bars | A folder or the PNG set | Images named as in `fight.json` `textures`, PNG, sizes exactly as `width`/`height`. |
| Gauges | Two PNGs (frame, fill) | 4x6 PNG as in `fight.json`. |
| Combo counter | Two PNGs (counter, punish) | 192x33 PNG as in `fight.json`. Optional position values as numbers. |
| Match rules | Number fields | Rounds to win 1 to 9. Ready, intro and result times and the round time limit entered in seconds, stored as frames (x 60), each at least 1 second. Spawn distance above 0 and at most 10 (range to confirm in Phase 0). Both `roster.json` and `scene.json` are updated together. Rule ids: `RULE_WINS`, `RULE_TIME`, `RULE_SPAWN`. |
| Controls (keyboard) | Keys mapped to button slots | `controls.json` maps each key to a **list** of button slots (1 to 16). One key may map to several slots (a chord), and one slot may be reached from several keys: the engine's own `Runtime\engine\data\keyboard-controls.json` does this (for example `D` = [1, 2], and slot 1 is on `A`, `Q` and `E`). So the validator must NOT reject a slot or a key for being used twice. It checks: each key is on the engine's accepted list (Phase 0 item 9), each slot is 1 to 16, and each direction key is valid. Rule ids: `KEY_UNKNOWN`, `SLOT_RANGE`. |
| Controls (gamepad) | One button per action, per character and pad side | Each action has one pad button. A button may not be used twice in one layout. Button and move names must be on the engine's accepted list (Phase 0 item 10). Pad slots: `"auto"` or a pad number; the two sides may not use the same pad. Rule ids: `PAD_DUPLICATE`, `PAD_UNKNOWN_BUTTON`, `PAD_UNKNOWN_MOVE`, `PAD_SAME_PAD`. |

Images must be PNG. Sounds must be WAV. Fonts must be TTF. Any other type is refused with a message naming the accepted types.

## 6. Behaviour rules

- **Never damage the installed game.** Before the first change, copy the files that will change to `import_tool\backups\<timestamp>\` with a manifest. Every change is written as a new file first, then swapped in. A failed import leaves the game as it was.
- **Undo.** Each item panel has **Restore default** (from the backup or from the stock files). A full **Restore everything** button restores the last backup.
- **No duplicates.** Adding a name that already exists asks: replace it, or cancel. Never write two entries with one name.
- **Copy, don't link.** Imported folders are copied into the game folder. Paths in `roster.json` are relative to the game folder.
- **Names.** Display names and file names are sanitized: only letters, digits, space, dash, underscore. The tool suggests a fix.
- **Screenpack changes.** Copy `Screenpacks\Default` to a new screenpack folder (for example `Screenpacks\Custom`) unless Phase 0 item 1 says otherwise. Change only the items the user touched. Keep `LICENSE.txt` and `NOTICE.txt`.
- **Two locations, two backup folders.** `player-controls.json` is in the user's profile, not the game folder. The backup routine copies it to `import_tool\backups\<timestamp>\profile\` and restores it there. The tool does not touch other files in that profile folder.
- **Controls and rules are all-or-nothing.** A key table or rule set is written only when every value in it is valid. The backup comes first, as for any other change.
- **Logs.** Write `import_tool\logs\import.log` with each action and the error. Plain text, no personal data.

## 7. Errors: message format

Every error uses this layout, in plain words, no stack traces shown to the user:

```
What happened: <one sentence>
Why: <likely cause>
What to try: <one to three numbered steps>
Details (for help): <file name, rule id>
```

Build the messages from a single table (`import_tool/errors.py` or similar) so they can be reviewed in one place. Each rule id in section 5 has at least one message. Example:

```
What happened: The health bar image "health.png" is 8 x 15 pixels.
Why: The game expects 4 x 15 pixels for this image.
What to try:
  1. Open the image in an image editor and resize it to 4 x 15.
  2. Save it as PNG and add it again.
Details (for help): HEALTH_SIZE, fight.json textures.health
```

## 8. The interface

- One window, title "FightingEngine Import Tool".
- A short line at the top: "Game folder: <path>" with **Change…** (auto-filled from `%LOCALAPPDATA%`). Show a clear warning if the folder is missing `Game.exe`.
- Eight panels in one column (or a tab for each): Characters, Stages, Title logo, Health bars, Gauges, Combo counter, Match rules, Controls. The first six use the same layout:
  - Title and one sentence: what this does.
  - "Accepts:" line with the file types.
  - **Add…** button, then the list of installed items with **Remove** and **Restore default**.
- **Match rules panel:** one number box per setting, each with its allowed range and the stock value beside it, plus **Restore stock**. Times are shown in seconds. Write both `roster.json` and `scene.json` in one step.
- **Controls panel:** two tabs.
  - **Keyboard:** a table of actions (Up, Down, Left, Right, then each button by its engine number, labelled as Phase 0 item 9 allows). Click a row, press the new key. Duplicates and unknown keys are shown in the row, with the error text. Writes `controls.json` in the game folder.
  - **Gamepad:** a character picker (the roster's characters), then a table of the same actions, each with a pad button picked from a list (Phase 0 item 10). Two pad slots at the top: "Player 1 pad" and "Player 2 pad", each **Auto** or a numbered pad, with a **Controller Test** button that asks the user to press a button on the chosen pad. A row shows its error in place. Writes `player-controls.json` in the user's profile folder.
  - **Restore stock** on each tab resets only that tab. Nothing is written until every row on the tab is valid.
- A status bar at the bottom: last action and its result.
- Plain English labels. Avoid "schema", "JSON", "manifest" in the UI. Use them only in the details line.
- Keyboard: Enter confirms, Esc cancels. Large buttons, readable text (at least 12 pt).

## 9. Phases and deliverables

**Phase 0 (investigation).** Output: `import_tool/ENGINE_FACTS.md` with section 4 answers and file references. No code changes. Stop and report if a fact blocks the design.

**Phase 1 (core library, no GUI).** Output: a Python package in `import_tool/` with:
- validators for each item type (section 5), including the match rules and key table checks,
- the error table (section 7),
- the install functions: add/remove/restore for each item, writing `roster.json` safely,
- backup and restore (section 6).
Command-line test harness: `python -m import_tool.check <folder>` prints PASS or the error block.

**Phase 2 (GUI).** Output: the window in section 8, calling the Phase 1 functions only (no logic in the GUI).

**Phase 3 (packaging).** Output: a single Windows executable and a short `import_tool/README.md` written for a non-technical user: how to start it, what each panel accepts, how to undo.

**Phase 4 (tests).** Output: test folders under `import_tool/tests/fixtures/`:
- a good fighter (a copy of an existing installed fighter, renamed, with no game assets committed; if the user has no second fighter, use `FightMan` renamed, and keep it out of git),
- one bad fighter per error rule,
- gamepad tests: a layout for a character with no saved entry, a duplicate button, an unknown button and move name, both sides on one pad, a saved pad number that is not connected, and a `player-controls.json` the engine has written with extra fields,
- rule tests at the range limits (1 and 9 rounds, the shortest and longest time limits, spawn distance at both ends), a duplicate key, an unknown key name, and a `roster.json` that disagrees with `scene.json`,
- the stock screenpack copy and one good replacement health bar, title logo, gauge and combo image set (generated placeholder PNGs of the right sizes are fine).
Run the Phase 1 functions against every fixture. Expected results are written next to each fixture.

## 10. Verification rules (from AGENTS.md)

- Do not call a result "works" from a file check alone. The user tests by hand in the **editor** (Play Match Pack) and in the **game**. Report what was tested and by whom.
- After any change to the tool: run its test harness, and list every changed line in the summary.
- Do not commit game assets, credentials, decryption material or extracted files. Copy changed files into a git clone before any push (the working folder is not a clone).

## 11. Decisions (user-confirmed 2026-12-27)

1. Write straight into the installed game folder, with backups: **yes**.
2. Screenpack changes go into a copy (`Screenpacks\Custom`); `Default` stays untouched: **yes**, subject to Phase 0 item 1.
3. Python, packaged as a single `.exe`: **yes**.
4. The duplicate `FightMan` entry in `roster.json` is **intentional** (developer's design, per the user, 2026-12-27). Leave it as it is; it is not an open item.
5. Version 1 does not export a match pack: **no, later** (the user did not object to the default).
6. Round rules and key rebinding are in version 1 (added by the user, 2026-12-27). Spawn distance goes with the match rules panel.
7. Gamepad mapping is in version 1, in the Controls panel (added by the user, 2026-12-27). Phase 0 items 9 and 10 must be confirmed before that part is written.

## 12. Report back

When Phase 0 is done, report the facts found and any open items. Phase 1 may start once Phase 0 is reported, unless a Phase 0 finding contradicts decision 2 (then ask first).

## 13. Scope list

Everything the engine lets a user customise, with what the tool could do with it, is in `import_tool/CUSTOMIZABLE.md`. Version 1 is the eight items in section 1 (the six original items, plus match rules and controls). The rest is candidate work for later phases.
