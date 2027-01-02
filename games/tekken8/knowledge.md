# Tekken 8 knowledge: data facts and symptom → cause → fix

Only what comes from Tekken 8's data or rules. Engine facts are in `KNOWLEDGE.md`, the game's formats and tools in `game.md`,
its fighting rules in `system_mechanics.md`. Rows that name a single move are Paul's; they stay here because the cause is in the game's data.

## Data facts
- Tekken 8's combo extender is called Tornado, and so are our gauge and rules. Only the state keeps FightMan's own name, `nj_bound`. "Bound" is the extender of Tekken 6 and Tag 2, or a wall bound. Normal-hit tornados are listed under `reactions` in `mechanics_paul.json`.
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
| Strings don't blend / no delay window | execute = 1; Tekken start_frame ignored | `add_cancel_timing.py` + `string_timing()` (STRING_DELAY = 8) |
| Stances (CS qcf, qcb sway) won't start | first down input enters FightMan crouch, which had no motion routes | idle routes copied into crouch states |
| An early qcf+2 comes out as f+2 (outside Heat) | "first entry wins" let the Heat version, which has a condition, push out the normal direct route | `add_motion_attacks()` in `gen_fe.py`; tests `paul level ... qcf+2 early` |
| Dashes look wrong | FightMan dash clips | REBIND in `assemble_project.py` (Pl_sDASHF 30 f, sDASH_00B 35 f) |
| Sway / Cormorant Step -> Deep Dive missing; standing moves missing from stances | group lists expanded only for idle; direction-only cancels dropped | `commands_for()` — `build_spec.py` (checked in the simulator) |
| Can't leave Deep Dive with back or other moves | "hold b" cancel dropped; list has no fall-through | HOLD_TARGETS — `build_spec.py`; STANCE_FALLTHROUGH — `gen_fe.py` (checked in the simulator) |
| While Rising / sidestep moves never come out | crouch and sidestep states only had idle routes | MOVEMENT_EXTRA, `movement_lists`, motions kept first — `movement_routes()` (checked in the simulator) |
| Backdash cancel (b,b,d/b,b,b) and qcf > sidestep > qcf fail | FightMan's crouch/rising states have no dash, stances no sidestep | `movement_extra()`, `add_stance_sidesteps()` — `gen_fe.py` (checked in the simulator) |
| Win / lose pose snaps to default | *_hold states still used FightMan clips | `round_win_hold`, `round_lose_hold` in `mechanics_paul.json` (untested) |
| Damage too high | Tekken damage on 100 health | DAMAGE_SCALE = 100/190 — `gen_fe.py`, hits and throws (checked in the simulator) |
| Nothing connects after the first hit of a low parry combo | the parry spends the tornado, so every hit counted as one after a tornado: low and far | the rule `after_tornado` also asks for `parried < 0` - `parry_combos()` in `tekken_defence.py` |
| No sidestep out of a sway (sway cancel, Deathfist) | the sway states had only their attacks; the game goes to `Bodyswy2` with all normal routes | `STANCE_SIDESTEP` in `gen_fe.py` |
| d, d/f, d, d/f gives no Deep Dive | the crouch dash waited for forward; command 0x408 (d/f pressed anew) was read as d/f held | `CROUCH_DASH`, `DIVE_AGAIN` in `gen_fe.py` |
| Highs hit moves that duck, lows hit moves that jump | the status of a move and its change (property 0x81FC) were not read; the `airborne` mark alone doesn't stop lows | `03_spec/tools/add_crush.py`, `crush()` in `gen_fe.py` |
| Attacks out of a stance come out too early | the game's start frame was used only for states with hits | `string_timing()` in `gen_fe.py` |
| Second wall splat never happens in a combo on the wall | hits on a splatted body only hold or drop it | moves under `resplat` in the mechanics file; limit: `wall_splats` in the Fairness System |
| Only the first hit of a string connects as a combo ender (Paul's d+4,2,1+2) | that hit throws the opponent 2 m up | list the string's first hits under `string_lift` in the mechanics file: a small fixed lift |
| The first hit after a low parry does full damage | the parry is no hit, so the combo count was still 0 | the parry's state notes the frame (`set.parried`), the damage rows accept it like a launcher - `tekken_damage.py` |
| Combo damage off, or full damage again after a tornado | FightMan scales grounded strings too, and `hit.juggles` restarts after a tornado | own `air_hits` counter in `tekken_damage.py`; percentages under `damage_scaling` in `mechanics_paul.json` |
| Pupils all black | iris texture baked without the eye white | `bake_eye()` - `bake_textures.py` |
| Black frayed edge on the wrist bandage; fuzzy see-through hair | alpha blending; bandage opacity mask not baked | OPACITY - `bake_textures.py`; `fix_materials()` sets MASK - `assemble_project.py` |
| d, d/f, f+2 on the same frame gives f+2, not Deathfist (also f,F+2/3/4) | plain motion starts the stance or dash first | `add_motion_attacks()` - `gen_fe.py` |
| DPD.2 whiffs up close | hand 0.26 m out on the active frame, 0.61 m two frames later | ACTIVE_EXTRA = 2 - `gen_fe.py` |
| f,F+3 never hits | limb code 0x2e unknown, hitbox dropped | `hits_override` - `mechanics_paul.json` |
| ws1,2 and ws3,2 missing | not in the generated move list | added to `paul_movelist_DRAFT.json`; clips through `add_clips.py` |
| d+1,4,2 skips the 4 | game start frame is one before the hit | `string_timing()` - `gen_fe.py` |
| Wrong launches / knockdowns | reaction guessed from one letter of the Wavu note | `pick_reaction()` + `wavu_paul_notes.json` - `build_spec.py` |
| f+2 and running 2 do only the strike | hit-throw transition not exported | `hit_throws`, `throw_pairs` - `mechanics_paul.json` |
| Running 2 grabs only airborne opponents | `when` limited it, as on Wavu | drop `when` under `hit_throws` (`throw_needs_hit` already excludes block) - `mechanics_paul.json` |
| Thrown opponent stands up for 3 frames, then lies down | victim clip ends face down, next state is face up | `victim_next = down_prone` - `mechanics_paul.json` |
| Heat Burst has no slow motion | nothing slowed the opponent | `SlowOpponent` controller - `mechanics_paul.json`, `gen_fe.py` |
| Homing moves have no trail | not generated | `homing_effects()` - `gen_fe.py` |
| Paul has no wakeup kicks when knocked down | the spec only has standing moves; floor states were FightMan's | `add_wakeups()` - `tekken_floor.py`, clips from `02_normalize/anim_floor`, names in `03_spec/clips.json` |
| Moves with a capital L or M on Wavu pass through a lying opponent | `targets` overrides `hits_down`; the hitbox is above the body | no `targets` line plus `floor_reach()` - `gen_fe.py` |
| A string repeats its last hit, or stops one hit early | hidden copy of the move that goes on by itself (cancel with command 0) | `THROUGH` - `build_spec.py`; `state_frames` + `next` - `mechanics_paul.json` |
| Hold-back / hold-d/f cancels do nothing | cancels with a direction only are left out of the spec | `CANCEL_TARGETS`, `FLAG_CANCELS` - `build_spec.py` |
| Full-crouch d/f+2, d/f+4 give the standing moves | crouch states used the idle list | `movement_routes()` - `gen_fe.py`, moves in `EXTRA_MOVES` |
| Tapping u/f gives a sidestep; no attacks in the air | step route took any "up then neutral" | `jump_moves()`, `jump_routes()` - `gen_fe.py` |
| Paul ends a sidestep crouched with his back turned | names ending in `Rv` are the back-turned set | `REBIND` - `assemble_project.py` |
| Perfect input always or never comes out | windows were widened for strings | `EXACT` / `PERFECT` - `build_spec.py` |
| Tornado refused in a fresh combo, or possible twice in one | a 4-second timer set by any tornado move that landed | set only while the opponent is in `borrowed:0::nj_bound`, cleared by the hit with `combo.hits == 1` - `state_text()`, TORNADO_* in `gen_fe.py` |
| The opponent floats 2 m up in the tornado, no time for a dash after it | the engine's juggle flight ran before the clip | own state `nj_bound`; `vertical`/`horizontal` 0 in TORNADO_ROUTE - `tekken_tornado.py` |
| After a d+1+2 opener the tornado counted as unused | at contact `combo.hits` still has the count before the hit, so the second hit reads 1 | every move marks the tornado used when it hits an opponent in the tornado state - `state_text()` |
| Combos after a tornado carry too far | hits after it used the normal juggle pop and drift | AFTER_TORNADO in `gen_fe.py` (`vertical` 3.0, `horizontal` 1.2) |
| 1+2 comes out in 15 frames | release acted at once | `execute` on `extra_commands` - `mechanics_paul.json` |
| Deep Dive 1 passes over an opponent in the tornado, or only pops them like a jab | It is a high, and the tornado body lies low; Tekken's tailspin reaction was not built | `tekken_tailspin.py`, `TAILSPIN_ROUTE` and `tornado_version()` in `gen_fe.py`; moves in `tailspin` in the mechanics file |
| Juggles drop although they work in Tekken | FightMan's launch lasts 48 frames for every move, and relaunching moves were plain air hits | air time from the wiki's advantage (`tekken_launch.py`), `relaunch` list in the mechanics file |
| u/f+4 gives the somersault or a jump kick unless both are pressed in the same frame | the take-off state's own routes name no direction and win | `jump_routes()` in `gen_fe.py`: they need up released |
| A cancel plays the same wind-up twice (f,F+2,2 then b) | the cancel's clip starts with the first 20 frames of the move it leaves | `CANCEL_AT` in `derived_clips.py`: the clip starts where the move was left |
| Deep Dive then b gives a backsway | rolling from d/f over d to b reads as qcb | `dive` gauge and `route_tests` in `mechanics_paul.json`, back route from frame 20 |
| Pressing too late gives nothing instead of the ordinary version | the game's list ends with the perfect window | a late window under `extra_commands` |
| Floor hits all look the same | one bounce for every move | `floor_hits` in the mechanics file, clips from the game's `downed` reactions - `add_floor_hits()` in `tekken_floor.py` |
| A tornado move next to a wall spins the opponent instead of splatting | the tornado route came first, and it had `wall_impact = weak` | `SPLAT_FIRST`, `SPLAT_AIR` in `gen_fe.py`; the tornado isn't used up |
| Which reaction does a move cause in the air? | The game stores it: move -> hit conditions (0x18 each) -> reaction list (0x70 each, moves from +0x50). Requirement 723 = airborne | Read it there before guessing from the wiki. Paul's Tornado moves also have a row with requirement 724 and `dw_AIR_twist`; `aDw_drill_L` is DPD.1's tailspin |
