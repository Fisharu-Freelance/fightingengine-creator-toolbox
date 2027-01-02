# Engine facts

How the engine behaves, for any source game. Search it for a field or a word before you read it through.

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
  gauge changes, so an attacker gauge set on contact works as "once per combo" (gauge `tornado`).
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
- **Counts within a combo:** `combo.hits` runs on through a tornado or splat but includes grounded hits; `hit.juggles` starts again after a tornado.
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
