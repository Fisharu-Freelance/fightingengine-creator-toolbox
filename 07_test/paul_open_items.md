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

1. **Movement cancels too restrictive** — **built, needs testing.** Dashes and sidestep buttons added to crouch, rising, sidewalk
   and run-stop states; crouch out of a run; tap-sidestep out of both stances and Deep Dive. Backdash still can't cancel
   straight into another backdash (as in Tekken): go through d/b.
2. **Stance → stance transitions** — **built, needs testing.** Hold d/f in Sway, b+3+4 sway (from frame 15) or Cormorant Step
   → Deep Dive. Group lists now expanded for every state; the Sway → Deep Dive cancel was a direction-only entry.
3. **Deep Dive cancel** — **built, needs testing.** b or d/b rises out (frame 20 after d/f+3+4, frame 10 after a stance);
   standing moves outside the DPD list (d+1+2 ...) also come out from that frame.
4. ~~df+1+2 throw never comes out~~ — **resolved (user correction):** the throw meant was uf+1+2 and it works. df+1+2 is
   Paul's Rage Art (`p_pl_ragearts00`, gated by a Rage test), so it only comes out in Rage — worth one check in Rage.
5. **Win pose / quote** — **built, needs testing.** Win holds the clip's last pose, quote at frame 5. The lose pose had the same
   problem and now loops Paul's own clip.
6. **Missing textures at wrists and eyes; hair fuzzy and see-through.** Lead: check the v2 pack's materials (pack.json,
   fighter.json materials) for the wrist/eye meshes (missing image, wrong UV map, or alpha). Hair: alpha-blend sorting —
   switch hair material to alpha clip (cutout) in the .blend and re-export. Texture bake script: `bake_textures.py`.
7. **No Tekken SFX; no homing effect.** States use FightMan's `reel:strike_*` hit sounds. Lead: export Tekken common impact SE
   (Sound/Common or Se folders, Wwise .wem → 16-bit WAV with vgmstream), add to `audio/paul/bank.json`, set hit/guard/counter
   sounds per level in gen_fe `state_text`. Homing: Wavu marks homing moves; add a green ribbon via `20-move_effects` /
   `07-effects` (FightMan's ribbon format: points on bones) on those states.
8. **Damage too high** — **built, needs testing.** Hits and throws scaled by 100/190 (Tekken 8 health is 190 since v3.02.01).
   Combo scaling in `06-combo.ferules` not reviewed yet.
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
13. **While Rising and Sidestep moves** — **built, needs testing.** WS1-4 from crouch (release down) and the first 5 rising
    frames; SS.1 and SS.3 with neutral + button in either sidestep (they start on frame 9).
14. **Running 2 does only the hit, not the hit-grab.** Lead: the follow-up after contact is a ChangeState on hit or a
    `throw_needs_hit = true` throw. Check the move's Tekken cancel list for the on-hit transition and add it as an
    after_contact `[Event]` (gen_fe already converts MoveHit ChangeState) or as a throw.
15. **Backsway 3,2,1 should end in a bound, doesn't knock down.** Same as items 10/12 (reaction of the last hit).

## Defaults that may need tuning
`STRING_DELAY = 8`, `MULTI_LENIENCY = 3` (gen_fe), `THROW_REACH = 0.45`, `THROW_MIN_RANGE = 1.1` m, input buffer
`16-input_buffer.ferules` frames = 15 (FightMan's).
