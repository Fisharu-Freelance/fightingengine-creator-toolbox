# Pipeline knowledge base — symptom → cause → fix

Read this before debugging. Search it for the symptom (Ctrl+F an error string or a word like "throw", "float",
"buffer"). Each entry is short on purpose: it names the cause and the file/function that now handles it.
Character-specific status lives in `07_test/<character>_open_items.md`.

## Where things are
| What | Path |
|---|---|
| Rebuild the Paul project (assemble → generate → lint) | `05_generate/tools/rebuild_paul.py` (plain Python, no bpy; also runs in Blender) |
| Generator + linter | `05_generate/tools/gen_fe.py` (`apply`, `lint`, `parse_routes`) |
| Project assembler (FightMan base + imported model) | `05_generate/tools/assemble_project.py` |
| Spec (single source of truth) | `03_spec/character_spec.json` (backup before timing: `character_spec_pre_timing.json`) |
| Tekken cancel timing → spec | `03_spec/tools/add_cancel_timing.py` |
| Paul mechanics (Heat, throws, rounds) | `06_mechanics/mechanics_paul.json` |
| Blender build | `04_blender/paul_retro_build.blend` (239 bones; 545-bone backup `paul_retro_build_545bones_backup.blend`) |
| Add-on export (current) | `04_blender/paul_retro_build_v2/paul_retro_build/` |
| Editor install | `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0` (override: `FE_DIR`) |
| Editor projects | `...\0.1.0\Projects\Paul` (generated; deleted+rebuilt each time), `Character-02` (raw import of v2) |
| Base character | `...\0.1.0\Characters\FightMan` |
| Tekken raw data | `01_extract/raw/tekken8/paul/TK8_PAUL/moveset.motbin/.anmbin` (Polaris_TKDataModEditor extractor) |
| Tekken move names (kamui hashes) | `Reference Material/Polaris_TKDataModEditor/Polaris_TKDataModEditor/data/kamui-hashes/data.json` |
| Tekken readers | `03_spec/tools/` tk8motbin, tk8anim, tk8mvl, tk8movelist_map, stance_follow, dump_cancels, build_spec, add_cancel_timing |
| Engine reference text | `Reference Material/FightingEngine_0.1.0_ref` (manual HTML, `Runtime/engine/data/combat-fields.json` = every valid field name) |

Editor loop: run `rebuild_paul.py` → editor File > Open `Projects\Paul\character.fedef` → toggle **Emulator** off/on
(otherwise Output says "The emulator engine build doesn't match your edits") → check the Output tab.

## Engine facts learned the hard way (FightingEngine 0.1.0)
- **Buttons are bit masks B1=1 … B16=32768.** FightMan: B1-B4 = Dash/Backdash/Step L/Step R, P = B10 (512), G = B11, K = B13 (4096).
  Paul uses B5-B8 = LK 16, RP 32, LP 64, RK 128 (`button_names` in character.fedef). Tekken's own masks are 1/2/4/8 (motbin).
- **`buttons = 96` needs both keys on the same frame** (manual: "P+K counts only when both keys arrive on the same frame").
  Use `pressed_any = M` + `held = M` instead (one key fresh, all held). gen_fe `btn_fields()`.
- **Route timing:** `start`/`end` = input window in the current state (1-based, inclusive); `execute` = earliest frame the
  target starts, earlier input waits. execute = 1 cuts the current move off → strings "don't connect".
- **A state's routes only cover `start..end`.** If a state is longer than its routes' `end`, input is dead for the rest of it
  (Paul idle was 129 f from FightMan with routes ending at 70).
- **Routes are per state.** Moves only come out from states that list them. FightMan movement states (walk, crouch,
  dash, run, turn, sidestep) need the character's own routes copied in, or they keep FightMan's attacks.
- `.fecmd`: a single direction must be an array `directions = [2]`; comma lists `1, 2, 3` are fine.
- `.festate` takes `[Event N]`, `[Sound N]`, … — MUGEN-style `[State x, Label] type=` blocks are `.fecs` script only
  (error "unknown or misplaced state field").
- Bone-local offsets in rules (`11-floor_support_points`, `05-colliders` a/b) are in the **model's bone units**. FightMan's
  Root has scale 0.01 (cm). Copying them to a metre-scale model lifts it into the air ("character floats").
- GPU skin palette = **512 bones max** ("Character exceeds GPU palette capacity").
- `internal/character.festate` → `moves.<state>._label` = display name in the editor's state list / Move List panel.
- `internal/rules/00-_command_list.ferules` = Move List presentation only; each entry's `match` must equal one route
  exactly ("Command list references missing input route"). Combat routes stay authoritative.
- **Throws** (`throw`, `throw_options`, `throw_needs_hit` in a .festate):
  - every throw entry needs an explicit `directions` list — without it the throw never triggers;
  - when `throw_options` exist the plain `throw` field does not fire: put the front throw in as the last option with
    `when.test = "opponent.body.opponent_sector == 0"` (sectors 0 front, 1 left, 2 rear, 3 right; side and back throws confirmed working in the editor);
  - `throw_needs_hit = false` grabs on range (`maximum_distance`) during active frames;
  - entry fields: attacker, victim (reaction key in 23-reactions), anchor (attacker|victim), distance, maximum_distance,
    damage, damage_frame (0-based), directions, held, order, when.
- Other field names worth knowing (from combat-fields.json): `queue_ahead_frames` (character input queue), `string_execute`,
  `throwable`, `throwable_by_move`, `opponent_throwable`, `state_kind`, `stance`, `body_marks`, `custom_state`.
- `.feanim` `pose_times = [t, t, ...]` (seconds, one per state frame): repeat one time to hold a pose.
- Controllers usable in scripts: `SuperPause` (stops the opponent; `pause_rank`, `pause_projectiles`), `HitBy`/`NotHitBy`,
  `AttackMulSet`, `DefenceMulSet`, `Helper`.

## Tekken data facts
- Cancel entry: `command` (high dword = buttons 1/2/4/8 | 0x40000000, low dword = direction bits), `window` (start,end),
  `start_frame` = when the follow-up begins (→ FE `execute`), `move_id`, `option`. Command 0x8012 = shared group list.
- Most stance/movement cancel lists are mainly 0x8012 group lists; `build_spec.py` expands them for every state
  (`commands_for()`). No attack state uses a group list. Inspect any move with `03_spec/tools/dump_cancels.py`.
- Cancels with no button bit (high dword 0, low dword < 0x8000) = "direction held" (Sway d/f -> Deep Dive, Deep Dive b -> rise).
  `fe_input()` ignores them; the stance ones are kept through HOLD_SOURCES / HOLD_TARGETS in `build_spec.py`.
- Requirement 220 = character id (Paul 0): shared lists hold every character's entries, filter on it.
- SS.1 / SS.3 are only in `sSTEP_01L/R` (neutral + button, start frame 9), not in `sSIDE*` -> spec `movement_lists`.
- Max health: 180 at launch, 200 in v2.00.02, 190 since v3.02.01 (190: dotesports only). FightingEngine: 100.
- Entries with window 1-1 into a two-button move = Tekken's same-frame leniency (1 then 2 → 1+2). gen_fe gives them 3 frames.
- Throw pairs `_n`/`_y` share one space: victim at origin, thrower offset in Top, facing in Rot. `export_throws.py` re-roots them.
- Throw routing in initiator cancel lists: requirement 1600 + param 3 front, 4 back, 5 left, 6 right; command 0x10 = back held.
- Intros/wins are not in the unencrypted paks (cinematics hold LevelSequences only); round states use substitute clips.

## Symptom → fix log
| Symptom | Cause | Fix (where) |
|---|---|---|
| Fingers long and curly | importer keyed translations on rotation-only bones | key location only for bones with "p" tracks — `tk8_anim_import.py` |
| Knuckle pad deforms | pad weighted to wrong bones | `fix_knuckle_pad`, `shrink_knuckle_pad` — `tk8_weights.py` |
| "Character exceeds GPU palette capacity" | 545 bones | trimmed to 239 in the .blend |
| "action channel does not belong to this rig" | orphan fcurves after bone trim | removed orphans; restore FE Common Idle from backup if emptied |
| Editor import makes a bare sheet | New Character Sheet only binds idle | `assemble_project.py` merges FightMan's sheet |
| "Actor callback 9[0].clip: no clip named rise_up_hand_post" | FightMan-only animation layers | stripped in `assemble_project.py` (FIGHTMAN_ONLY_CLIPS) |
| Editor title says FightMan | `01-_info` name | set in `assemble_project.py` |
| Character floats high above the floor | FightMan cm offsets on metre bones | `root_scale()` conversion in `assemble_project.py` |
| Most moves unreachable | routes only in idle; idle 129 f vs routes to 70 | `movement_routes()`, idle frames = clip length — `gen_fe.py` |
| Two-button moves (1+2, 3+4, 1+3) hard/impossible | same-frame requirement | `pressed_any`+`held` — `btn_fields()` |
| Strings don't blend / no delay window | execute = 1; Tekken start_frame ignored | `add_cancel_timing.py` + `string_timing()` (STRING_DELAY = 8) |
| Stances (CS qcf, qcb sway) won't start | first down input enters FightMan crouch, which had no motion routes | idle routes copied into crouch states |
| Dashes look wrong | FightMan dash clips | REBIND in `assemble_project.py` (Pl_sDASHF 30 f, sDASH_00B 35 f) |
| Throw animation plays, never grabs | no `directions`; plain `throw` ignored with options | see Throws above — `merge_throws()` |
| Paul's states listed as raw ids | no `_label` | labels with Wavu input written by `apply()` |
| Sway / Cormorant Step -> Deep Dive missing; standing moves missing from stances | group lists expanded only for idle; direction-only cancels dropped | `commands_for()` — `build_spec.py` (untested in editor) |
| Can't leave Deep Dive with back or other moves | "hold b" cancel dropped; list has no fall-through | HOLD_TARGETS — `build_spec.py`; STANCE_FALLTHROUGH — `gen_fe.py` (untested) |
| While Rising / sidestep moves never come out | crouch and sidestep states only had idle routes | MOVEMENT_EXTRA, `movement_lists`, motions kept first — `movement_routes()` (untested) |
| Backdash cancel (b,b,d/b,b,b) and qcf > sidestep > qcf fail | FightMan's crouch/rising states have no dash, stances no sidestep | `movement_extra()`, `add_stance_sidesteps()` — `gen_fe.py` (untested) |
| Win / lose pose snaps to default | *_hold states still used FightMan clips | `round_win_hold`, `round_lose_hold` in `mechanics_paul.json` (untested) |
| Damage too high | Tekken damage on 100 health | DAMAGE_SCALE = 100/190 — `gen_fe.py`, hits and throws (untested) |

## Linter (gen_fe.lint) checks
State numbering/duplicates, active ranges, hitboxes registered, route targets exist, start ≤ end, single-direction arrays,
throw entries (attacker state, victim key, anchor, damage_frame, directions), controller-style sections, own-model clips,
Move List entries match exactly one route. Run after every change; 0 errors before opening the editor.
