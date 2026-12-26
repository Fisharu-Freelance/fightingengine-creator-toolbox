# Paul Phoenix (Tekken 8 → FightingEngine) — status and open items

Last tested: 2026-12-26 in the FightingEngine 0.1.0 editor emulator (Paul P1, FightMan opponent).
Read `../KNOWLEDGE.md` first. Rebuild with `05_generate/tools/rebuild_paul.py`; change the generator/spec/mechanics,
never hand-edit `Projects\Paul` (it is deleted on every rebuild).

## Working (confirmed by the user)
Model scale 1.87 m and standing on the floor; hands; basic front throws 1+3 / 2+4, Chest Crusher (2+4 with back held),
side and back throws; jab strings flow with a delay window; most single-input moves from idle and movement states;
Move List panel shows Paul's moves by name; uf+1+2 throw.

## Open items (user's list, with leads)
Each lead is a starting point, not a verified cause. Check against the Wavu wiki (https://wavu.wiki/t/Paul_movelist; `03_spec/wavu_paul_full.txt` is only a small partial copy) and the game's own cancel lists ( `03_spec/tools/dump_cancels.py <move names>` also prints start_frame and option).

1. **Movement → movement cancels too restrictive** (b,b,db,b,b backdash cancel; qcf, sidestep, qcf). FightMan's movement
   states only route to a few movement states, with late `start` frames. Lead: in `gen_fe.movement_routes()` add every
   movement route (dash, backdash, sidestep, crouch, walk) to every movement state with start = 1, execute = 1; crouch
   (db/d) must cancel backdash. Check Tekken's sDASH_00B / sSIDE* cancel lists for exact frames.
2. **Stance → stance transitions** (Backsway/Cormorant Step → Deep Dive). Spec shows no route p_pl_sway00b / p_pl_4wk /
   p_pl_hadoh00 → p_pl_3wk. **Strong lead:** `build_spec.py` expands shared group lists (command 0x8012) only for idle,
   and most stance cancel lists are group lists — `dump_cancels.py ... Pl_sway00B` shows one own entry (b+1+2) and
   group lists 1558, 0, 353. Expand groups for every state (filter to selected targets), then rerun add_cancel_timing.py.
   This probably also fixes item 13 and part of item 3.
3. **Deep Dive cancel** (hold back to leave; moves outside the DPD list such as d+1+2 also cancel it). Lead: route from
   p_pl_3wk / p_pl_hadoh_3 with `directions=[4]` (held) → idle or walk back, plus Paul's idle attack routes appended after
   the DPD list (same pattern as `movement_routes`).
4. ~~df+1+2 throw never comes out~~ — **resolved (user correction):** the throw meant was uf+1+2 and it works. df+1+2 is
   Paul's Rage Art (`p_pl_ragearts00`, gated by a Rage test), so it only comes out in Rage — worth one check in Rage.
5. **Win pose snaps to default; win quote too late.** `round_win` (Pl_RageArts_KO_n, 121 f) → `round_win_hold`, which still
   uses a FightMan clip. Lead: make round_win_hold hold Paul's last frame (own short clip or loop the final pose); move the
   `paul:vo_grf_win_00` sound from frame 60 to ~5 in `mechanics_paul.json` `round_states`.
6. **Missing textures at wrists and eyes; hair fuzzy and see-through.** Lead: check the v2 pack's materials (pack.json,
   fighter.json materials) for the wrist/eye meshes (missing image, wrong UV map, or alpha). Hair: alpha-blend sorting —
   switch hair material to alpha clip (cutout) in the .blend and re-export. Texture bake script: `bake_textures.py`.
7. **No Tekken SFX; no homing effect.** States use FightMan's `reel:strike_*` hit sounds. Lead: export Tekken common impact SE
   (Sound/Common or Se folders, Wwise .wem → 16-bit WAV with vgmstream), add to `audio/paul/bank.json`, set hit/guard/counter
   sounds per level in gen_fe `state_text`. Homing: Wavu marks homing moves; add a green ribbon via `20-move_effects` /
   `07-effects` (FightMan's ribbon format: points on bones) on those states.
8. **Damage too high.** Tekken 8 health is 180 (user said 190 — verify) vs FightMan 100, and Tekken scaling differs. Lead: scale
   `damage` by 100/180 in gen_fe (one constant, applied to hits and throw entries) and review `06-combo.ferules` scaling.
9. **Heat Burst: opponent in slow motion, Paul real time** (between no cinematic and full cinematic). Lead: look for a time-scale
   or hitstop-on-opponent field (search the player exe / combat-fields.json for "slow", "time_scale", "pause"); fallback
   `SuperPause` for a short duration on the opponent.
10. **Tornado → old Tekken bound** (legs-up ground state, one more string). FightMan has `nj_bound` / bound reactions. Lead: in
    build_spec `reactions()` map Wavu "T!" / tornado hit results to a bound reaction key instead of a launch.
11. **First hit of some multi-hit stance moves misses** (DPD 2,1: p_pl_hadoh_3rp hit at frame 14). Lead: check its hitbox
    bones/radius and whether the stance entry pushes the opponent out of range; compare to the game's hitbox offsets
    (colliders use a = b = 0 at bone origin — Tekken's offsets are dropped).
12. **Hit reactions wrong** (some launch instead of knocking down, launches too low, d+1+2 should give legs-up/bound).
    Lead: audit build_spec `reactions(level, hit)` against Wavu notes per move (KND, Launch, Tornado, Floor break, Heat Engager).
13. **While Rising and Sidestep moves can't be triggered.** WS moves exist (p_co_s_tlp00 ws1, p_co_s_tlk00 ws3,
    p_pl_s_trk00 ws4, p_pl_sidrp ws2); SS moves p_pl_sdhzlp00 SS.1, p_pl_shiranui SS.3. Lead: WS needs routes in FightMan's
    crouch-end states (rising from crouch); SS needs routes in sidestep_left/right (they currently get only the Tekken
    sSIDE*01Rv list, which holds a throw). Take them from the game's Pl_cr2st00_ / sSIDE* cancel lists.
14. **Running 2 does only the hit, not the hit-grab.** Lead: the follow-up after contact is a ChangeState on hit or a
    `throw_needs_hit = true` throw. Check the move's Tekken cancel list for the on-hit transition and add it as an
    after_contact `[Event]` (gen_fe already converts MoveHit ChangeState) or as a throw.
15. **Backsway 3,2,1 should end in a bound, doesn't knock down.** Same as items 10/12 (reaction of the last hit).

## Defaults that may need tuning
`STRING_DELAY = 8`, `MULTI_LENIENCY = 3` (gen_fe), `THROW_REACH = 0.45`, `THROW_MIN_RANGE = 1.1` m, input buffer
`16-input_buffer.ferules` frames = 15 (FightMan's).
