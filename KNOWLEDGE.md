# FightingEngine knowledge: facts and symptom → cause → fix

What holds for **any** source game. Search it for the symptom (an error text, or a word like "throw", "float", "buffer").
What holds for one game only is in `games/<game>/knowledge.md`; one fighter's status is in `characters/<name>/`.
The examples come from the first character, Paul from Tekken 8, so file and state names in them are his.
Which tool is general and which belongs to a game: `_shared/code_map.md`.
Engine reference, look here before trying things out: the official manual, on this computer in `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0\SDK\Documentation\en\guide` (13 controllers, 14 gauges and bars, 16 drawing and time, 20 stage falls), online https://fightingengine.com/docs/index.html (0.1.0; reactions, flight, gauges, events, attacks, combos, known issues each have a page), also
in FightingEngine's folder (local copy `Reference Material/FightingEngine_0.1.0_ref`); every valid field name is in `Runtime/engine/data/combat-fields.json`.

## Editor loop
Run the character's rebuild script (Paul: `rebuild_paul.py`) → editor **Ctrl+O** `Projects\Paul\character.fedef` again, even if it is open → wait for the switch → check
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
  traces every frame. Input keys: buttons, left, right, up, down. It shows states, hits and positions, not looks.
- **Opponent slow motion:** `[Event N]` `opponent_freeze = 3` every 4 frames = quarter speed, attacker in real time.
  `opponent_update_pause` is one freeze per move only (`[first,last]`, or updates x period frames).
- `reaction_routes` rows (first match wins) choose a reaction by posture, state, gauge ...; the check runs before this hit's own
  gauge changes, so an attacker gauge set on contact works as "once per combo" (gauge `bound`).
- **Wall splat**: `surface_reactions.wall_medium` names the state (ours: `tk_wall_splat` in `tekken_wall.py`).
  `combo.limits.wall` = splats per combo (from `wall_splats` in the Fairness System), `after_wall = 80` scales the damage after one. The check for wall states follows every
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
- **Crush, frame by frame:** `body_marks = [{"frames":[a,b],"crouching":true}]` makes highs miss. `"airborne":true` only makes hits juggle; for lows add an event with `frames = a-1, b-1`,
  `repeat = true`, `controller = {"type":"NotHitBy","level":"low","duration":1}` (level is a name, not a list). Written by `crush()` in `gen_fe.py`.
- Super freeze: `SuperPause` is refused in a state's events. Use the event fields `freeze`, `persistent_opponent_pause` and `pause_projectiles` together (`_shared/2d_style_moves.md`).
- Controllers usable in scripts: `HitBy`/`NotHitBy`,
  `AttackMulSet`, `DefenceMulSet`, `Helper`.
- In a state's `when`: `{"opponent":{"from":["borrowed:0::<state>"]}}` sees a state our own move lends (the plain name does not match; `borrowed:1::` when the attacker is player 2, checked by simulator).
  `combo.hits` is the attacker's count: N after the Nth hit, N-1 inside `reaction_routes`. `opponent.combo.hits` and `combo.points` read 0 there; `combo_add` takes a whole number, not a name.
- **Damage and combo rules** (`internal/rules/13-functions`): rows of `damage_dealt` are tried in order and the first match decides. They can test `hit.counter`,
  `hit.in_air`, `combo.hits`, `attack.traits.<name>`, own `health` and `gauge.<name>`, and `"opponent":{"stance":["lying"]}`. A variable declared under
  `vars` is read by its plain name (`air_hits`, not `var.air_hits`). `on_hit` runs after the damage and still sees the counts before this hit.
- **Counts within a combo:** `combo.hits` runs on through a bound or splat but includes grounded hits; `hit.juggles` starts again after a bound.
- **Tracking:** `turn.phases` with mode `track`. `lose_evading = true` is what lets a sidestep beat a move; `rate`, `budget` and `cone` matter less. There is no setting per side.
- **Breakable walls:** `wall_durability` in the stage against `wall_damage` on the move (`wall_break` in the mechanics file); they are back every round. Details in `_shared/cross_game_rules.md`.
- **Damage zones, ledges and the ring** (`hazards`, `motions`, `ring` in stage.json) are separate from `arena`: a test scene must pass them too, as `simulate.py` now does.
- **Block every height for a few frames:** `reversals` with `"deflect":true` and all three levels, no `victim`.
- **Between rounds** gauges and function variables are reset, also for an `on_round_start` hook. A gauge can't be carried over.
- **Armour:** `hit_rules = [{"without_traits":[...],"frames":[a,b],"refuse":"state"}]` takes the damage and keeps the move going.
- **Parry:** `reversals = [{"start","end","target","victim","levels"}]` on the defender's state; it gives the attacker the reaction `victim`.
- **Leaving a throw early:** a route in the thrower's state with `partner_reaction` frees both fighters. A route needs exactly one input; all nine directions = always.

- Camera: per move `camera_keys` (position, target, zoom), `camera_track`, `camera_on_hit`, `cinematic_hit`; the timeline has a camera row. Also controllers `CameraSet`,
  `EnvShake`, `ScreenFade`. `SuperPause` stops time. Read from the docs and schema, not used in a build yet.
- **Photo of a stage without starting a match:** `Runtime/Player/render_stage.exe view.json new.ppm` with {"stage","eye","target","fov_degrees","width","height"}; `fight_depth` (distance from
  the camera to the fighters) shows what `camera_occlusion` hides.
- Forms: `form` is a field of moves, links and conditions. Gauges carry over a change of form. A state without `form` belongs to the first model.
- The engine's `guard_button` and `neutral_guard` fields did nothing in our tests; `guards_by = state` with `holds_guard` (`stand`, `crouch`, `none`) works, also with a button.
- **Formulas instead of numbers:** `combat_rules` of a move takes strings for `damage`, `guard_damage`, `hit_stun`, `block_stun`. A `damage` formula skips the defender's `damage_taken`
  function; it can read `opponent.gauge.<name>` instead (unknown gauges read 0). `guard_damage` there overrides the one in `on_hit_if`.
- **States lent to the opponent** (hit reactions, also lying states) may not name your own variables or gauges in a route's test: "unknown formula name". While a fighter is in a lent state,
  its `actor_callbacks` and routes don't run; its `per_frame` functions do, but they can only set variables. So nothing leaves a hit reaction by a button.
- **Grab on range** (`throw_needs_hit = false`) still needs a hit shape that touches: ours is a sphere of 0.7 m on the chest.
- **A second form** (`merge_form.py`): needs its own `floor_support_points`; the skeletons must have equally many bones (a smaller one crashes the engine with "invalid vector subscript");
  lent reactions follow the form by themselves, the fighter's own ones need a copy per form. `set.x` in events is a string, `gauge_set.x` a number or formula.
- Slow motion for one side: `controller = {"type":"TimeScale","target":"opponent","value":0.2,"duration":40}` in an `[Event]`.
- **A picture on the screen:** controller `DrawSprite` (manual 16). In a rules file it needs `image` (a name), `resolution` [w, h], `pixels` (all RGBA bytes as one hex string), and for a strip of cells
  `frames` and `value` (which cell). At most 262,144 pixels. Example: the Heat chain in `hud()`, `tekken_heat.py`.
- `health_add`, `opponent_health_add` and `set.<variable>` accept expressions, also with own variables from `functions`.

## Pictures without the editor
The match player photographs itself; its window stays hidden while it does (`fightingengine_sokol.exe --assets PACK --roster PACK/roster.json --gpu-skin
--screenpack PACK/Screenpacks/Default --render-size 960x540 --capture-frame out.bmp` plus one of these):
- `--capture-after-frame N`: a menu picture. `--ui-key confirm --ui-steps 1` first presses keys in the menu.
- `--capture-match-frame N`: frame N of the fight. A fight has to be started first: send the keys to the program's own (hidden) window.
- Easiest for one move: in a copy of the exported pack add an event `when match.frame == 30`, `goto` the move, to `Characters/Player/internal/rules/03-actor_callbacks.ferules` (slot 9). Attack keys sent to the window did not arrive.
Loading takes up to 40 s. Set `ready_frames` and `intro_frames` in the pack's roster.json to 1, or the first seconds are the intro.

## Symptom → fix log
| Symptom | Cause | Fix (where) |
|---|---|---|
| Marks on a test checklist are gone after reopening | the app opens a local .html as a temporary page; its browser storage is thrown away | open it with `.\pipeline checklist`, which saves each mark in `characters/<name>/test_results.json` (`07_test/tools/checklist.py`) |
| Bloody Roar: a string stops halfway or gives another move (P,K,P,2K after K; 3K,K,4K gave 3K,K,K) | a string list also counts when its first move came out inside another string | `tree()` in `games/bloody_roar_extreme/tools/bre_system.py` joins them; air attacks stay as listed |
| "Character exceeds GPU palette capacity" | 545 bones | trimmed to 239 in the .blend |
| "action channel does not belong to this rig" | orphan fcurves after bone trim | removed orphans; restore FE Common Idle from backup if emptied |
| Editor import makes a bare sheet | New Character Sheet only binds idle | `assemble_project.py` merges FightMan's sheet |
| "Actor callback 9[0].clip: no clip named rise_up_hand_post" | FightMan-only animation layers | stripped in `assemble_project.py` (FIGHTMAN_ONLY_CLIPS) |
| Editor title says FightMan | `01-_info` name | set in `assemble_project.py` |
| Engine refuses the fighter: "Unknown bone: L_LowerLeg" | FightMan's hit shapes and floor points use his bone names; only Tekken skeletons share them | `fit_body.py`, called by `build_character.py`: names by body part, floor points measured on the model's skin |
| Legs swing with the upper body, gaps at the waist | the add-on took a helper bone as pelvis and the pelvis as spine | `rig.roles` in the recipe - `make_pack.py` prints what it chose |
| Buttons do nothing in the last frames of walking, or commands reach past the end | borrowed commands end where FightMan's clip ends | `fit_commands()` in `build_character.py` |
| Character floats high above the floor | FightMan cm offsets on metre bones | `root_scale()` conversion in `assemble_project.py` |
| Most moves unreachable | routes only in idle; idle 129 f vs routes to 70 | `movement_routes()`, idle frames = clip length — `gen_fe.py` |
| Two-button moves (1+2, 3+4, 1+3) hard/impossible | same-frame requirement | `pressed_any`+`held` — `btn_fields()` |
| Throw animation plays, never grabs | no `directions`; plain `throw` ignored with options | see Throws above — `merge_throws()` |
| Paul's states listed as raw ids | no `_label` | labels with Wavu input written by `apply()` |
| Armour absorbs a low or throw | the attacker's move lacks `traits.low_hit` / `traits.throw_hit` | `tekken_defence.py` marks every state of Paul and the dummy; FightMan's files have comments behind values, strip them. The original FightMan has no marks |
| Low parry doesn't come out, d/f blocks instead | a state with `holds_guard` blocks before `reversals` are read | d/f has its own crouch states without it (`low_parry()` in `tekken_defence.py`) |
| Throw can't be broken | the victim's lent state takes no input | the thrower's `_n` state reads `opponent.buttons` and leaves with `partner_reaction`; a route needs an input, so all nine directions. Buttons per throw: `throw_breaks` in `mechanics_paul.json` |
| Every game broke throws in its own way, nobody could learn it | each game's rule was copied | one rule, 29 Dec 2026: D or F for normal throws, D + F for command throws, 20 frames (`_shared/throw_breaks.md`; `BREAK` in `throws.py`) |
| A throw "does nothing" in a test | the simulator's idle opponent guards, and some grabs have a longest distance | let the opponent attack at the moment of the grab, start at 0.3 m |
| Air throw: the victim drops at once, or it can't be broken | the victim's state was airborne and counted as landed; and a standing state can't be entered in the air | `throws.py`: the engine puts a held victim on the floor: hold it standing and lift its clip to the thrower's hands, let it fall after the hit (`raised()`, settings `lift`, `low`); the break leaves through `t_drop_` |
| Zaki's chain can't be seen | the original draws it in code, there is no model | `chain_weapon.py`, block `chain` under `sheet` in her recipe |
| No button does anything with the back to the opponent | every route asked for `back_turned: false` | own routes with `back_turned: true` in idle, `movement_set_turn_idle` and the turned crouch (`tekken_back_turned.py`); a clip that starts turned away needs `turn.entry = face` |
| Second button of a string ignored (3,2 at some speeds; Alice's K,K) | press fell inside `hitstop` | hitstop 0 - `gen_fe.py`, `bre_system.py`; for every new game |
| Simulator very slow, or "engine:" with no message | a process that loads Paul takes 2.5 GB; too many at once, or `timeout` stopped it | at most 2-3 processes, many tests in each |
| Editor's Tech menu: only "Tech forward" can be picked | it reads the OPEN character's lying states and wants a target with "tech" + `_back/_forward/_left/_right` and a direction-only input; FightMan's side techs use buttons | `add_techs()` - `tekken_floor.py` (`tech_back` = tech in place; Paul needs it too) |
| Imported stage: walls are a square around the `ring` guide | the importer keeps only the ring's bounds | write `arena.outline` (corners) and `edges` ("wall" each) into `stage.json` - `04_blender/tools/build_cage.py` |
| Only one wall splat per combo | the engine's `limits.wall` in `06-combo.ferules` is 1 | `wall_splats` in `_shared/fairness/settings.json` (default 2), or a game's own `wall_splats` in `damage_rules.json` |
| Opponent touches a wall but doesn't splat | the move has no `wall_impact` | `auto` in `state_text()`: knockbacks, launches and air hits splat, standing hits don't; `medium` / `strong` make every hit splat, `weak` none |
| Wall breaks, but the opponent drops in front of it and its picture stays | a body in free flight loses its speed at the wall | `BREAK_ROUTE` in `gen_fe.py`: knockdown reaction with `near_wall` |
| Walls never break | every move has `wall_damage = 0` | list the moves under `wall_break` in the mechanics file - `wall_wear()` in `gen_fe.py` |
| A fighter knocked off a ledge lands on their feet; one who walks off snaps to the floor below | FightMan's `pit_fall` lands in `idle`; its `movement_set_ledge_fall` lasts 1 frame | own state `tk_ledge_fall` landing in `down`, 90 frames - `add_ledges()` in `tekken_floor.py` |
| Body dips into the floor or hangs too high after a hit at the wall | the engine adds the juggle's leftover flight to the clip's height | splat state airborne by `body_marks` only; routes for hits on the wall with `"vertical":0,"horizontal":0` (`tekken_wall.py`) |
| Dummy won't load: `Move ...: no gauge "bound"` (lint still says 0 errors) | its borrowed moves got Paul's combo rules | `"combo_rules": False` in `build_dummy.py`; after a change to `state_text()` rebuild the dummy and play one test against it |
| "Outgoing wall graph must be passive" | an attack is reachable from `down`, which `wall_bounce_air` lends to the other fighter | end the wall fall in a lying state without inputs (`tk_wall_down`) - `add_wakeups()` in `tekken_floor.py` |
| "Move.throwable: expected a string" | `throwable = false` is not a plain field | `body_marks = [{"frames":[1,n],"throwable":false}]` - `tekken_floor.py` |
| A move entered part-way jumps metres forward | the clip's travel up to that frame is applied at once | cut the clip and restart its travel: `charged()` - `derived_clips.py` |
| A sound list in `[Sound N]`: random choice unproven | documented for hit sounds only, and unchecked (the simulator lists sounds with `sounds=True`) | one `[Event]` per line with `when = {"test":"(match.frame % 3) == 0"}` - `gen_fe.py` |
| An event in `actor_callbacks` with `sound` stays silent | sounds of events play only in states; checked with the simulator | the character's rule `33-voices` for pain and knockout (light, heavy, ko; one set, no forms), `[Sound N]` in states - `bre_system.py`, `System.voices` |
| What does a fighter say, and when? | the engine can list it | `simulate.run(..., sounds=True)`, then `presentation_sounds` of the case: frame, side, kind, sound. Round intros don't run in the simulator |
| Standing still doesn't block | FightMan guards by holding back; the engine's `neutral_guard` switch does nothing | `guards_by = state` + `holds_guard` per state - `neutral_guard()` in `tekken_floor.py` |
| Practising defence alone: nobody plays the dummy | | it attacks by itself: H next drill, Y back, T off (`training_drills.py`). It reads `opponent.buttons`, counts in a `per_frame` function, and routes with all nine directions start the attack |
| A fighter's bar or text stands on the other player's side, only on some stages | its side was read from `position.x <= 0`, but a stage may start the fight away from its middle | compare with `opponent.position.x` - `hud()` in `tekken_heat.py`, `training_drills.py` |
| A random choice always comes out the same | a formula with `match.frame` repeats when the attacks have a fixed rhythm | step a number every frame (`(seed * 109 + 853) % 4096`) and read it only at the attack |
| Playing against the computer | 0.1.0 has no CPU player (searched manual, menus and program, 28 December 2026); practice mode only: P2 guard, counter, five recordings of 60 s, looped or random | own logic is possible the way `training_drills.py` does it: `opponent.position`, `.attack_frame`, `.health`, `.gauge` and a stepped random number choose the state. Not built for a real fighter yet |
| Editor: Tech / Guard Mode "Standing guard" is on, the dummy still gets hit | the setting only works on opponents without `guards_by = state`; it doesn't move them out of `idle` | build the training dummy without it: `neutral_guard(folder, idle=False)` |
| The second hit of a blocked string connects | block stun lent by the attacker ignores `holds_guard` | guard keys left out of `reactions`, so the defender plays his own - `neutral_guard()` |
| Throws never touch a fighter with `guards_by = state` | `level = throw` is skipped | throws get `level = unblockable` - `state_text()` |
| Homing moves miss a sidestep, or a linear move follows one | attacks had no `turn.phases` | TRACKING in `gen_fe.py` (normal, good, homing); per move under `tracking` in `mechanics_paul.json`. `lose_evading` decides more than the turn rate |
| An attack must reach further only against one opponent state | Hitboxes have no condition, and `collider_patch` only changes boxes | A copy of the state with an extra volume, and a route before the normal one with `when.opponent.from` (`bound_version()` in `gen_fe.py`) |
| Early input ignored after one move, fine after others | `input_buffer` skips a target the move already leads to with the same input | give the move's own route a `when` of its own - `string_timing()` in `gen_fe.py` |
| The character feels slow after every move, early presses are lost | the state lasts as long as the clip; games give control back earlier | length = first active frame + the game's recovery, `idle` blends over the rest; stuns with `combat_rules` - `tekken_recovery.py` |
| `hit_stun` or `block_stun` on a move is refused | they are not plain fields | `combat_rules = {"block_stun":20,"hit_stun":27}`; formulas such as `"hit.counter ? 0 : 27"` work |
| A body hit on the floor lands the wrong way round | the engine turns the body until its pose fits the first frame of the reaction | the first frame must lie as the body lies: one frame of the lying pose in front of the clip - `floor_clips()` in `tekken_floor.py` |
| Walls don't turn see-through | the stage has no `camera_occlusion`; it is off by default | `camera_occlusion` in stage.json: everything nearer to the camera than the fighters by `margin` fades within `fade_distance`, except below `ground_height` - `build_dojo.py` |
| The sky of a stage shows stripes | the stage's lamps light each face of the ring differently | base colour black, picture only as emission - `own_light` in `build_stage.py` |
| Rain or snow of a stage doesn't show | `speed` is metres per frame, not per second; `burst` 1 emits nothing visible | `_shared/stages.md`, `DROPS` in `build_stage.py` |
| Fighters are blue or dark on a colourful stage | they get the stage's light | `environment.fighter_light` in stage.json - `rules()` in `build_stage.py` |
| An imported model with bones comes in as a white ball | Blender adds a helper ball for bones and it was taken for the model | leave out `custom_shape` of the bones - `model()` in `build_stage.py` |
| A sidestep can't be cut short by another one | the step states had no routes for up and down | `step_commands()` in `gen_fe.py`; the window starts after the tap that began the step |
| A juggled body drops to the floor in the middle of its flight | `hit_stun` also ends air reactions | `"hit.in_air ? 0 : 27"` (0 = the reaction's own length) - `tekken_recovery.py` |
| No early input after blocking | block stun passed through `guard_ready`, one frame without commands | block reactions lead to `idle` - `tekken_input.py` |
| No early input after being hit | hit stun is the attacker's copy of the state and doesn't listen | `idle` looks back over the last frames on its first frame - `look_back()` in `tekken_input.py` |
| Sidestep by itself after a crouch | `after_reactions` replays the released down | leave `movement_set_crouch_end` out under `moves` of `input_buffer` |
| A gauge or variable loses a little every frame | health is a fraction and was cut off, not rounded | `int(health * N + 0.5)` - `tekken_heat.py` |
| An event's `test` doesn't see a gauge set at the same contact | tests on routes run after the events, tests on events before | let the later one look at the gauge, not at the condition again |
| A transformed fighter turns back after every hit | hit reactions end in `idle`, which belongs to the first form | gauge plus an event with `goto` on frame 0 of `idle` - `_shared/new_character.md` |
| Error "cannot be used in a custom state, because it belongs to one character" on an attack | `custom_state` (here for its `damage_taken`) is only allowed in states without a hitbox | less damage during an attack: `controller = {"type":"DefenceMulSet","target":"self","value":0.75,"duration":13}` in an `[Event]` |
| A motion and then the button (qcf, then 1) gives the stance and loses the button | the early cancel into the stance was accepted as soon as the motion was done | the bare motion may only take over on the last frame, `pressed_early()` in `tekken_defence.py` |
| The next hit of a string misses an opponent who was just knocked down or lifted | a body in `slam_front` can't be hit by it, and the juggle clip floats 2 m high even after a small lift | a reaction of its own that stays on its feet until the next hit could come, then goes on to the fall: `trip()` in `tekken_defence.py` |
| An event on frame 0 of `movement_set_run_start` never fires | a run enters that state at about frame 12 | cover a range of frames, `"0, 31"` - `tekken_run.py` |
| Errors when a lent state (`custom_state`) counts or reads something | it may use neither names of one fighter nor its fields | variables as `"set": {"custom_state.x": "..."}` with values as text, `next = self:idle`, no `movement_fallback`. It does read `input.up` and so on of the fighter who is in it - `quick_recovery()` in `bre_system.py` |
| A move that switches to another version of itself hits late, or hits everybody who sidesteps | the new state blends in, so the limb arrives 4 frames late; `turn.entry = face` turns it again | `blend_frames = 0` and no `turn.entry` in the second state: `twin()` in `tekken_defence.py` |
| A fighter thrown out of a lent state by `goto = self:<role>` stands up in mid-air | he has no such role in `24-receiver` | ask first, through a gauge of the attacker (`opponent.gauge.x` in the lent state; the fighter's own gauges are refused) - `escapes()` in `bre_system.py` |
| Leaving a flight, forward and back are swapped | `airborne.horizontal_on_entry` counts along the way he was thrown | swap the sign for states entered out of a flight |
| A new character tips over in every clip that isn't in the Blender pack | `add_clips.py` left out the up-axis for an animated bone without a parent | fixed there. Proof: a clip that is in both ways must give the same matrices |
| Punches go to the side, all of them miss | the game's clips look along another axis than its model | turn the clips after the extraction (`kofmi_turn.py`). Seen in the check picture of the rig: the mannequin must face the viewer in the picture before last |
| Slow motion starts and ends with a jerk | one `TimeScale` for the whole time | several short ones in a row (0.7, 0.4, 0.1 ... 0.45, 0.75); `value` must be a plain number, `duration` counts real ticks - `slow_steps()` in `gen_fe.py`, `heat_smash()` in `tekken_heat.py` |
| Charging a move changes nothing you can see, or the levels come too close together | the game slows the wind-up while the button is held | `charge` in the mechanics file: speed per frame range while `bit(held_buttons, N)` - `gen_fe.py` |
| Bars on the screen without a name | a gauge with a `color` gets a plain bar | leave `color` out and draw it: `DrawBar`, `DrawText`, `DrawRect` in an event of `actor_callbacks` slot 9 - `hud()` in `tekken_heat.py` |
| "Hold forward" triggers by accident | the test only looks whether forward is down at the contact | count the frames it is held in a `per_frame` variable (`dash_hold`) - `tekken_heat.py` |
| Damage of a throw comes before or after the slam | `damage_frame` | the frame in which the head reaches the floor in the simulator's trace (`humanoid_points`) |
| The opponent falls to a lower floor, the other fighter stays above | stages only know falls as ring-outs | an always-true route with a `test` on `opponent.ground.height` into a running state - `add_ledges()` in `tekken_floor.py` |
| The select screen draws only seven fighters and no cursor once they have portraits | the engine (0.1.0) allows few picture changes per screen; frame, portrait, frame, portrait uses them up | `05_generate/tools/select_frames.py`: all frames become one picture; `make_match_pack.py` calls it |
| A fighter from a newer game looks flat or blurry although his textures are large | folds and muscles are in the normal maps, which the character look doesn't draw | `04_blender/tools/paint_detail.py` paints them into the colour textures; `assemble_project.py` does it wherever a `_normal.png` lies next to the `_base.png` |
| Ring-out: the attacker runs off the edge after the fallen opponent | our fighters follow down drops of 0.6 to 2.5 m (`add_ledges()`) | a ring-out needs a drop of more than 2.5 m; `ring_out=True` in `stage_designs.py`, as on the School Roof |
| A throw after a hit must not come on a counter hit | throws are decided before `hit.counter` and `on_hit` are known | in the function hook `before_contacts` note whether the opponent is attacking (`opponent.attack_frame`), test that variable - `counter_at` in `tekken_heat.py`. Require `opponent.move.first_active > 2` as well when the variable is still read during the throw: being thrown counts from 0 too and passes as an attack (`throw_notes()`) |
| A move must be blocked standing and crouching | one `level` per move; `guard_high`, `guard_low`, `stand_guard`, `crouch_guard`, `dual_direction_guard` and a `hits` list in the .festate do nothing | make it a mid and switch to a low twin on the frame before it hits unless the opponent stands: `special_lows()` in `tekken_defence.py`; only against a crouching opponent: `both_heights()`. A shot: two shots, `targets` standing/airborne and crouching, and a third without `targets` with `when` opponent lying |
| A fighter has no voice, and no error says so | a `sound` that is not in the bank is ignored by lint and engine | the names in the bank are the file names; the build now stops (`voices()` in `bre_system.py`). Other names: `pattern` in the recipe's `voice` |
| `key 'texture' not found` when a shot has its own model | the model's `fighter.json` needs a top-level `texture`, also with only one material | `save()` in `kofmi_effects.py` |
| `authored_hits ... Unknown authored` after adding `[Hit n]` blocks | a later step wrote a field at the end of the file, into the last `[Segment]` | write hit blocks after all other steps (`put_boxes` in `build_character.py`) |
| `transition 1.start: frames start at 1` | a hit on frame 1 leaves no frame before it for the swap between standing and crouching guard | hits start on frame 2 or later (`pj_table.py`) |
| A button alone comes out instead of the motion that ends with it, in a chain | the button's command stands before the motion's | motions first; `chain()` in `build_character.py` sorts them |
| `expected a formula string` in 13-functions | a number as value of `set` | write it as text: `"0"` |
| A shot that should lie on the floor is gone | touching the floor removes it | let it stop at least 20 cm above the floor |
| The picture of a standing shot vanishes when it hits | a shot is removed by its hit, with its model | a second shot only for the picture: `moving` false, `contact_only` true, `unblockable`, 0 damage - `shoot()` in `kofmi_system.py` |
| A cancel pressed right at the hit is lost | the freeze of the hit eats frames before the cancel window opens | start the route at the hit, `execute` at the window - `routes()` in `kofmi_system.py` |
| The defender should react by himself (guard break, guard cancel) against every opponent | his guard reaction is the attacker's state | event in `03-actor_callbacks` slot 9 with `goto`; `guarding` = in guard stun |
| A build stops with `no clip te_264` although the game has the move | the move has a script but no motion of its own on the disc | find an animation with the same length, hit frames and limb; `same_motion` in the recipe |
| A fighter hit high in the air turns into "lying" before he lands | the attack's `hit_stun` ends the falling reaction | leave `hit_stun` out for that hit and use a reaction that lasts until the floor (`reaction` in `anti_air`) |
| `Unknown authored attack field` in a [Hit] or [Segment] | a field was written behind the shapes of an attack | write it in front of `active`: `put()` in `anti_air.py` |
| Own flame models look like white blocks | tiny pictures are shown without smoothing, and the stage lights are added | enlarge the picture, darken `base_color` (`TINT` in `kofmi_effects.py`); turn crossed cards so that one faces the side camera |
| A bar on the HUD belongs to nothing | FightMan's gauge `easy_power` | remove it from `14-gauges`; the bars' own picture is blue, so a yellow `color` shows green |
| Attacks do nothing in the first half second of a run | FightMan runs through `dash_forward` and `run_start` first; both are other states | make the dash the run itself, or give both the commands |
| A button pressed just before a move ends is lost when the move's `next` isn't idle | the engine's input buffer only knows idle's commands | copy the next state's commands into the move with `start = end - 8`, `execute` = last frame: `pressed_early()` in `tekken_defence.py` |
| Frame numbers in a simulator trace are 60 too high | the round starts 60 frames before the first input | lead = length of the trace minus length of the inputs - `find_combo.py` |
| A throw carries the opponent too far | the pair's own travel | take the same distance off both clips - `shorter_pair()` in `derived_clips.py` |
| A guard break still lets the opponent block | the stun was copied from a block stun with `guard_stun = true` | leave that field out - `guard_break()` in `tekken_heat.py` |
| A move needs other numbers while a mode runs (Heat, a form, a power-up) | | a second state for it, its route placed first with `test` on the mode's gauge - `heat_version()` in `gen_fe.py` |
| An attacker's route can't start a pair of own clips (`partner_reaction` refused) | the key is looked up in the opponent's own table | event `controller = {"type":"TargetState","value":"<own custom_state>"}` on frame 0 of the next state - `tekken_tackle.py` |
| `opponent_health_add` knocks out at once | it is a fraction of full health, not points | divide by 100; damage scaling doesn't touch it |
| Damage of a move that chains early is lost | an event on the frame of a route's `execute` doesn't fire | put it at least 2 frames earlier |
| A new clip shows the old motion | `add_clips` skips names that are already in the import | give derived clips their own name |
| A move passes under a juggled opponent | launch clips float up to 2.4 m high, hands don't | `reach_up` in `hits_override`, `floor_reach()` in `gen_fe.py` |
| One block in the air is needed, the engine has none | | an airborne state with `reversals` and `deflect` - `a_air_guard` in `bre_system.py` |
| The whole PC stalls while tests run | too many engines at once: up to 4 GB each, then Windows moves memory to the disk | `simulate.py` limits them by free memory; `pipeline system --engines N` for fewer |
| An attack never hits a lying opponent, even with `hits_down` | a `targets` list leaves lying victims out | no `targets` field; range by `level` and `hits_down` |
| A chain button pressed before the hit is lost | `when` with `contact.` is judged at the press, not at `execute` | keep the press in variables (`early_at`, `early_button`), then a route with all nine directions as input and those variables in `when` - `kofmi_system.py` |
| A launch lasts 4 frames | the speeds stand in the reaction's state; the engine takes them from the attack | `reaction_routes` with `vertical`, `horizontal`, `gravity` |
| The victim stands up for 3 frames before lying down | reaction leads straight into `down` | lead it into `down_after_air` |
| Route for standing victims ignored right after a knockdown | the posture is `rising` | a row for `rising` too |
| `registration.json` not found in an old folder when building | the import report keeps the path of that day; the project was moved | `assemble_project.py` `registration()` looks in this project's `04_blender` |
| `airborne.landing_probe: Unknown bone: R_Foot` | the jump states name FightMan's foot | `fit_body.py` puts in the model's foot |
| A thin spike sticks out of the head after bones were merged | the merged bone stands twice in a vertex; Blender keeps only the last weight | add the weights of equal joints before writing the GLB |
| Attacks late in a jump do nothing | the fighter is past the opponent and the command wants `back_turned: false` | leave that condition out of air commands (`blocks()` in `build_character.py`): cross-ups work |
| Jumps are far too high with an own clip | root and hips both carry the rise (`airborne.motion = animation`) | `fly` in `motions`: the hips keep the old height minus the root's share |
| A thrower in the air never comes down | the throw state has gravity 0, the fall state keeps it | a short state with gravity between them (`t_drop_…`, `throws.py`) |
| A crouching or air throw grabs nobody | `tekken_defence.py` set every ranged grab to standing opponents | throws whose `throw_options` name a stance are left alone |
| `no gauge "easy_power"` | FightMan's jab string asks for it | keep the gauge, without colour (`supers.py`) |
| The last hits of an automatic string miss | every hit pushes the opponent on | `chain_push` in the recipe |
| The power bar hardly fills | `health` in formulas and conditions is a share, 0 to 1, not points | times 100 for percent (`supers.py`) |
| Poses from the recipe's `motions` don't show for the usual hits, blocks and launches ("this build has no state hit_mid") | These states have no file in the project, they come from the engine's `SDK/Presets/DefaultReactions` | `motions.py` reads their length and motion from there |
| My fighter's own hurt pose never shows, the opponent shows it instead | Engine rule: a hit plays the attacker's reaction, refitted to the victim (SDK guide 20) | Nothing to fix; lying, getting up and blocking are the fighter's own |
| A launched victim's head goes through the floor | The new pose turns over in the air while only the hips follow the old flight | `motions.py`: the lowest bone stays 5 cm above the floor (`FLOOR`) |

## Linter (gen_fe.lint) checks
State numbering/duplicates, active ranges, hitboxes registered, route targets exist, start ≤ end, single-direction arrays,
throw entries (attacker state, victim key, anchor, damage_frame, directions), controller-style sections, own-model clips,
Move List entries match exactly one route. Run after every change; 0 errors before opening the editor.
