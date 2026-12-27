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
| Test stage with close walls (a cage, about 30 s to rebuild) | `04_blender/tools/build_cage.py`; `simulate.py --stage cage` for the same walls without the editor |
| Headless test: play inputs in the real engine, no editor | `07_test/tools/simulate.py` (`--opponent dummy`; `"P1 inputs \| P2 inputs"`) |
| Before/after check of 176 moves and floor options | `07_test/tools/regression.py`, results in `07_test/baseline.txt` |
| Current edits: the user's list, status, where each kind of change goes | `07_test/paul_edit_list.md` |
| Add Tekken clips without Blender or a new import | `05_generate/tools/add_clips.py` (list: ADDED_CLIPS in `rebuild_paul.py`) |
| Training opponent with Tekken floor options (copy of FightMan) | `05_generate/tools/build_dummy.py` -> `...\0.1.0\Projects\TekkenDummy` (deleted+rebuilt each time) |
| Techs, wakeup kicks and rolls shared by Paul and the training opponent | `05_generate/tools/tekken_floor.py` (`add_techs`, `add_wakeups`; called by `rebuild_paul.py` and `build_dummy.py`) |
| Wavu on-hit notes, tags (drives reactions) | `03_spec/wavu_paul_notes.json` |
| Paul mechanics (Heat, throws, rounds, reaction overrides, hit-throws) | `06_mechanics/mechanics_paul.json` |
| Blender build | `04_blender/paul_retro_build.blend` (239 bones; 545-bone backup `paul_retro_build_545bones_backup.blend`) |
| Add-on export (current) | `04_blender/paul_retro_build_v2/paul_retro_build/` |
| Editor install | `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0` (override: `FE_DIR`) |
| Editor projects | `...\0.1.0\Projects\Paul` (generated; deleted+rebuilt each time), `Character-02` (raw import of v2) |
| Base character | `...\0.1.0\Characters\FightMan` |
| Tekken raw data | `01_extract/raw/tekken8/paul/TK8_PAUL/moveset.motbin/.anmbin` (Polaris_TKDataModEditor extractor) |
| Tekken move names (kamui hashes) | `Reference Material/Polaris_TKDataModEditor/Polaris_TKDataModEditor/data/kamui-hashes/data.json` |
| Tekken readers | `03_spec/tools/` tk8motbin, tk8anim, tk8mvl, tk8movelist_map, stance_follow, dump_cancels, build_spec, add_cancel_timing |
| Engine reference text | `Reference Material/FightingEngine_0.1.0_ref` (manual HTML, `Runtime/engine/data/combat-fields.json` = every valid field name) |

Editor loop: run `rebuild_paul.py` → editor **Ctrl+O** `Projects\Paul\character.fedef` again, even if it is open → wait for the switch → check
the Output tab. Don't save Paul in the editor after a rebuild, and don't use Apply Edits / Start Emulator to load one: they use the copy
already open. The emulator can't be stopped while the editor is open (Ctrl+F5 only shows its view); if a rebuild doesn't load, restart the
editor. Read from the editor's code; the reload itself is not confirmed by hand yet.
Opponent: **Emulator Settings > Match Setup… > 2P Opponent** → `Projects\TekkenDummy\character.fedef`.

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
  - `throw_needs_hit = true` + `throw_options` = a strike that becomes a throw on hit. Posture is read after the hit reaction
    has started: `{"stance":["airborne"]}` never matches; use `not` standing/crouching.
- **Headless engine:** `Runtime/bin/check_match_playback.exe SCENE P1.fedef P2.fedef CASES.json OUT.json` runs real matches and
  traces every frame. Input keys: buttons, left, right, up, down. It shows states, hits and positions, not looks or sound.
- **Opponent slow motion:** `[Event N]` `opponent_freeze = 3` every 4 frames = quarter speed, attacker in real time.
  `opponent_update_pause` is one freeze per move only (`[first,last]`, or updates x period frames).
- `reaction_routes` rows (first match wins) choose a reaction by posture, state, gauge ...; the check runs before this hit's own
  gauge changes, so an attacker gauge set on contact works as "once per combo" (gauge `bound`).
- **Wall splat**: `surface_reactions.wall_medium` names the state (ours: `tk_wall_splat`, clip `wDm_AirF_00`, its height made in `tekken_wall.py`).
  `combo.limits.wall = 1` allows one per combo, `after_wall = 80` scales the damage after it. The check for wall states follows every
  later branch, so no wakeup attack can be reached from one: the opponent gets up by itself.
- **States one fighter lends the other** (victim reactions, wall falls; `borrowed:` in a trace) must not lead to a state with attack branches:
  "Outgoing wall graph must be passive". A borrowed state returns to the owner's own sheet with `next = self:<role>` (roles in 24-receiver)
  and needs `custom_state = {}`.
- **Throws can swap sides** (dummy 1+3): forward/back in later inputs swap with them, also in tests.
- The Tech menu and Guard/Counter settings belong to the editor's emulator only. "After wake-up" counters start once the opponent is standing.
- `hitstop` > 0 drops button presses that land inside it. FightMan uses 0 on every attack.
- `.fepose` = "FEPOSE01", u32 frames/bones/fps, bone names (u32 length + text), then a 4x4 float32 world matrix per bone per frame.
  `add_clips.py` matches the editor import exactly except the thumbs (up to about 13 degrees off).
- Other field names worth knowing (from combat-fields.json): `queue_ahead_frames` (character input queue), `string_execute`,
  `throwable`, `throwable_by_move`, `opponent_throwable`, `state_kind`, `stance`, `body_marks`, `custom_state`.
- `.feanim` `pose_times = [t, t, ...]` (seconds, one per state frame): repeat one time to hold a pose.
- Controllers usable in scripts: `SuperPause` (stops the opponent; `pause_rank`, `pause_projectiles`), `HitBy`/`NotHitBy`,
  `AttackMulSet`, `DefenceMulSet`, `Helper`.
- In a state's `when`: `{"opponent":{"from":["borrowed:0::<state>"]}}` sees a state our own move lends (the plain name does not match; `borrowed:1::` when the attacker is player 2, checked by simulator).
  `combo.hits` is the attacker's count: N after the Nth hit, N-1 inside `reaction_routes`. `opponent.combo.hits` and `combo.points` read 0 there; `combo_add` takes a whole number, not a name.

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
- A string's early input can go through a twin move (`Pl_Swlk` 2 -> `Pl_Swlk_Y`, which cancels itself later): the twin is not in
  the spec, so the early window looks missing. Hitbox limb codes above 0x13 are not in the limb table (0x2e = left foot).
- Heat Burst is i16 for the opponent but hits on frame 62 of the animation: the game slows the opponent.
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
| Sway / Cormorant Step -> Deep Dive missing; standing moves missing from stances | group lists expanded only for idle; direction-only cancels dropped | `commands_for()` — `build_spec.py` (checked in the simulator) |
| Can't leave Deep Dive with back or other moves | "hold b" cancel dropped; list has no fall-through | HOLD_TARGETS — `build_spec.py`; STANCE_FALLTHROUGH — `gen_fe.py` (checked in the simulator) |
| While Rising / sidestep moves never come out | crouch and sidestep states only had idle routes | MOVEMENT_EXTRA, `movement_lists`, motions kept first — `movement_routes()` (checked in the simulator) |
| Backdash cancel (b,b,d/b,b,b) and qcf > sidestep > qcf fail | FightMan's crouch/rising states have no dash, stances no sidestep | `movement_extra()`, `add_stance_sidesteps()` — `gen_fe.py` (checked in the simulator) |
| Win / lose pose snaps to default | *_hold states still used FightMan clips | `round_win_hold`, `round_lose_hold` in `mechanics_paul.json` (untested) |
| Damage too high | Tekken damage on 100 health | DAMAGE_SCALE = 100/190 — `gen_fe.py`, hits and throws (checked in the simulator) |
| Combo damage off, or full damage again after a bound | FightMan scales grounded strings too, and `hit.juggles` restarts after a bound | own `air_hits` counter in `tekken_damage.py`; percentages under `damage_scaling` in `mechanics_paul.json` |
| Armour absorbs a low or throw | the attacker's move lacks `traits.low_hit` / `traits.throw_hit` | `tekken_defence.py` marks every state of Paul and the dummy; FightMan's files have comments behind values, strip them. The original FightMan has no marks |
| Low parry doesn't come out, d/f blocks instead | a state with `holds_guard` blocks before `reversals` are read | d/f has its own crouch states without it (`low_parry()` in `tekken_defence.py`) |
| Throw can't be broken | the victim's lent state takes no input | the thrower's `_n` state reads `opponent.buttons` and leaves with `partner_reaction`; a route needs an input, so all nine directions. Buttons per throw: `throw_breaks` in `mechanics_paul.json` |
| Pupils all black | iris texture baked without the eye white | `bake_eye()` - `bake_textures.py` |
| Black frayed edge on the wrist bandage; fuzzy see-through hair | alpha blending; bandage opacity mask not baked | OPACITY - `bake_textures.py`; `fix_materials()` sets MASK - `assemble_project.py` |
| Second button of a string ignored (3,2 at some speeds) | press fell inside `hitstop = 4` | hitstop 0 - `gen_fe.py` |
| d, d/f, f+2 on the same frame gives f+2, not Deathfist (also f,F+2/3/4) | plain motion starts the stance or dash first | `add_motion_attacks()` - `gen_fe.py` |
| DPD.2 whiffs up close | hand 0.26 m out on the active frame, 0.61 m two frames later | ACTIVE_EXTRA = 2 - `gen_fe.py` |
| f,F+3 never hits | limb code 0x2e unknown, hitbox dropped | `hits_override` - `mechanics_paul.json` |
| ws1,2 and ws3,2 missing | not in the generated move list | added to `paul_movelist_DRAFT.json`; clips through `add_clips.py` |
| d+1,4,2 skips the 4 | game start frame is one before the hit | `string_timing()` - `gen_fe.py` |
| Wrong launches / knockdowns | reaction guessed from one letter of the Wavu note | `pick_reaction()` + `wavu_paul_notes.json` - `build_spec.py` |
| Tornado should be the old bound | no bound mapping | BOUND_ROUTE + `bound` gauge - `gen_fe.py`; normal-hit bounds under `reactions` in `mechanics_paul.json` |
| f+2 and running 2 do only the strike | hit-throw transition not exported | `hit_throws`, `throw_pairs` - `mechanics_paul.json` |
| Running 2 grabs only airborne opponents | `when` limited it, as on Wavu | drop `when` under `hit_throws` (`throw_needs_hit` already excludes block) - `mechanics_paul.json` |
| Thrown opponent stands up for 3 frames, then lies down | victim clip ends face down, next state is face up | `victim_next = down_prone` - `mechanics_paul.json` |
| Heat Burst has no slow motion | nothing slowed the opponent | `SlowOpponent` controller - `mechanics_paul.json`, `gen_fe.py` |
| Homing moves have no trail | not generated | `homing_effects()` - `gen_fe.py` |
| Editor's Tech menu: only "Tech forward" can be picked | it reads the OPEN character's lying states and wants a target with "tech" + `_back/_forward/_left/_right` and a direction-only input; FightMan's side techs use buttons | `add_techs()` - `tekken_floor.py` (`tech_back` = tech in place; Paul needs it too) |
| Imported stage: walls are a square around the `ring` guide | the importer keeps only the ring's bounds | write `arena.outline` (corners) and `edges` ("wall" each) into `stage.json` - `04_blender/tools/build_cage.py` |
| Opponent touches a wall but doesn't splat | the move has no `wall_impact` | `auto` in `state_text()`: knockbacks, launches and air hits splat, standing hits don't; `medium` / `strong` make every hit splat, `weak` none |
| Body dips into the floor or hangs too high after a hit at the wall | the engine adds the juggle's leftover flight to the clip's height | splat state airborne by `body_marks` only; routes for hits on the wall with `"vertical":0,"horizontal":0` (`tekken_wall.py`) |
| Dummy won't load: `Move ...: no gauge "bound"` (lint still says 0 errors) | its borrowed moves got Paul's combo rules | `"combo_rules": False` in `build_dummy.py`; after a change to `state_text()` rebuild the dummy and play one test against it |
| "Outgoing wall graph must be passive" | an attack is reachable from `down`, which `wall_bounce_air` lends to the other fighter | end the wall fall in a lying state without inputs (`tk_wall_down`) - `add_wakeups()` in `tekken_floor.py` |
| "Move.throwable: expected a string" | `throwable = false` is not a plain field | `body_marks = [{"frames":[1,n],"throwable":false}]` - `tekken_floor.py` |
| Paul has no wakeup kicks when knocked down | the spec only has standing moves; floor states were FightMan's | `add_wakeups()` - `tekken_floor.py`, clips from `02_normalize/anim_floor`, names in `03_spec/clips.json` |
| Moves with a capital L or M on Wavu pass through a lying opponent | `targets` overrides `hits_down`; the hitbox is above the body | no `targets` line plus `floor_reach()` - `gen_fe.py` |
| A string repeats its last hit, or stops one hit early | hidden copy of the move that goes on by itself (cancel with command 0) | `THROUGH` - `build_spec.py`; `state_frames` + `next` - `mechanics_paul.json` |
| Hold-back / hold-d/f cancels do nothing | cancels with a direction only are left out of the spec | `CANCEL_TARGETS`, `FLAG_CANCELS` - `build_spec.py` |
| Full-crouch d/f+2, d/f+4 give the standing moves | crouch states used the idle list | `movement_routes()` - `gen_fe.py`, moves in `EXTRA_MOVES` |
| Tapping u/f gives a sidestep; no attacks in the air | step route took any "up then neutral" | `jump_moves()`, `jump_routes()` - `gen_fe.py` |
| Paul ends a sidestep crouched with his back turned | names ending in `Rv` are the back-turned set | `REBIND` - `assemble_project.py` |
| Perfect input always or never comes out | windows were widened for strings | `EXACT` / `PERFECT` - `build_spec.py` |
| A move entered part-way jumps metres forward | the clip's travel up to that frame is applied at once | cut the clip and restart its travel: `charged()` - `derived_clips.py` |
| A sound list in `[Sound N]`: random choice unproven | documented for hit sounds only, and the simulator shows no `[Sound]` cues | one `[Event]` per line with `when = {"test":"(match.frame % 3) == 0"}` - `gen_fe.py` |
| Bound refused in a fresh combo, or possible twice in one | a 4-second timer set by any tornado move that landed | set only while the opponent is in `borrowed:0::nj_bound`, cleared by the hit with `combo.hits == 1` - `state_text()`, BOUND_* in `gen_fe.py` |
| Bound floats 2 m up, no time for a dash after it | the engine's juggle flight ran before FightMan's bound clip | own state `nj_bound` with Tekken 8's `aDw_tatakiB`; `vertical`/`horizontal` 0 in BOUND_ROUTE; timing in TIMING/HITTABLE - `tekken_bound.py` |
| After a d+1+2 opener the bound counted as unused | at contact `combo.hits` still has the count before the hit, so the second hit reads 1 | every move marks the bound used when it hits an opponent in the bound state - `state_text()` |
| Combos after a bound carry too far | hits after it used the normal juggle pop and drift | AFTER_BOUND in `gen_fe.py` (`vertical` 3.0, `horizontal` 1.2) |
| Standing still doesn't block | FightMan guards by holding back; the engine's `neutral_guard` switch does nothing | `guards_by = state` + `holds_guard` per state - `neutral_guard()` in `tekken_floor.py` (dummy: `idle=False`, it stays open) |
| The second hit of a blocked string connects | block stun lent by the attacker ignores `holds_guard` | guard keys left out of `reactions`, so the defender plays his own - `neutral_guard()` |
| Throws never touch a fighter with `guards_by = state` | `level = throw` is skipped | throws get `level = unblockable` - `state_text()` |
| Homing moves miss a sidestep, or a linear move follows one | attacks had no `turn.phases` | TRACKING in `gen_fe.py` (normal, good, homing); per move under `tracking` in `mechanics_paul.json`. `lose_evading` decides more than the turn rate |
| 1+2 comes out in 15 frames | release acted at once | `execute` on `extra_commands` - `mechanics_paul.json` |

## Linter (gen_fe.lint) checks
State numbering/duplicates, active ranges, hitboxes registered, route targets exist, start ≤ end, single-direction arrays,
throw entries (attacker state, victim key, anchor, damage_frame, directions), controller-style sections, own-model clips,
Move List entries match exactly one route. Run after every change; 0 errors before opening the editor.
