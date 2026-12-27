# Paul Phoenix (Tekken 8 → FightingEngine) — status and open items

**New edits go in `paul_edit_list.md`**; this file is the record of what was built before that list.
Last tested by hand: 2026-12-26, before the changes below (editor emulator, Paul P1, FightMan opponent). "In the simulator" =
played through the real engine without a screen (`tools/simulate.py`): states, hits and positions checked; looks, sound and feel not.
Read `../KNOWLEDGE.md` first. Rebuild with `05_generate/tools/rebuild_paul.py`; change the generator/spec/mechanics,
never hand-edit `Projects\Paul` (it is deleted on every rebuild).

## Working (confirmed by the user)
Model scale 1.87 m and standing on the floor; hands; basic front throws 1+3 / 2+4, Chest Crusher (2+4 with back held),
side and back throws; jab strings flow with a delay window; most single-input moves from idle and movement states;
Move List panel shows Paul's moves by name; uf+1+2 throw.

## Open items (user's list, with leads)
Each lead is a starting point, not a verified cause. Check against the Wavu wiki (https://wavu.wiki/t/Paul_movelist; `03_spec/wavu_paul_full.txt` is only a small partial copy) and the game's own cancel lists ( `03_spec/tools/dump_cancels.py <move names>` also prints start_frame and option).

1. **Movement cancels too restrictive** — **built; works in the simulator, needs your test.** Dashes and sidestep buttons added to crouch, rising, sidewalk
   and run-stop states; crouch out of a run; tap-sidestep out of both stances and Deep Dive. Backdash still can't cancel
   straight into another backdash (as in Tekken): go through d/b.
2. **Stance → stance transitions** — **built; works in the simulator, needs your test.** Hold d/f in Sway, b+3+4 sway (from frame 15) or Cormorant Step
   → Deep Dive. Group lists now expanded for every state; the Sway → Deep Dive cancel was a direction-only entry.
3. **Deep Dive cancel** — **built; works in the simulator, needs your test.** b or d/b rises out (frame 20 after d/f+3+4, frame 10 after a stance);
   standing moves outside the DPD list (d+1+2 ...) also come out from that frame.
4. ~~df+1+2 throw never comes out~~ — **resolved (user correction):** the throw meant was uf+1+2 and it works. df+1+2 is
   Paul's Rage Art (`p_pl_ragearts00`, gated by a Rage test), so it only comes out in Rage — worth one check in Rage.
5. **Win pose / quote** — **built, needs your test (not simulated).** Win holds the clip's last pose, quote at frame 5. The lose pose had the
   same problem and now loops Paul's own clip.
6. **Eyes, wrists, hair** — **built, needs your test (seen in a Blender render only).** Eyes have white and iris, the bandage edge is cut
   out, hair is solid cutout instead of blended.
7. **SFX and homing effect** — **partly done.** Homing moves (f+3, f+4, DPD.1, SWA.4) get a green trail on the striking limb. Deathfist uses
   Paul's own clean-hit sound. **Still open:** all other hits use FightMan's sounds, because Tekken's common impact sounds are not in the
   exported files. They need an FModel export of the common SE first.
8. **Damage too high** — **built; works in the simulator, needs your test.** Hits and throws scaled by 100/190 (Tekken 8 health is 190 since v3.02.01).
   Combo scaling reviewed: FightMan already scales to 80/70/60/50%, nothing to change.
9. **Heat Burst slow motion** — **built; works in the simulator, needs your test.** The opponent runs at quarter speed until the hit,
   Paul in real time. Tune with `SlowOpponent` (freeze / every) in `mechanics_paul.json`.
10. **Tornado → old bound** — **built; works in the simulator, needs your test.** Tornado moves (b+1,2, db+2, CS.3+4, CS.1+2, SWA.1+2, DPD.2,1,
    SWA.3,2,1) bound an airborne opponent, once per combo (4 s). `df+2, b+1,2, b+1,2` = 5 hits, one bound.
11. **Multi-hit stance moves miss** — **built; works in the simulator, needs your test.** DPD.2, DPD.2,1 and DPD.2,3 land every hit at 1.2 and 2.0 m.
    Also fixed: f,F+3 never hit, ws1,2 and ws3,2 were missing, d+1,4,2 skipped the 4, strings dropped inputs in hitstop.
12. **Hit reactions** — **built; works in the simulator, needs your test.** Rebuilt from Wavu's normal and counter-hit columns. d+1+2 bounds on a normal hit.
    d+1+2's bound leaves time for a dash into d+4,2,1+2 (`paul_edit_list.md`, B2).
13. **While Rising and Sidestep moves** — **built; works in the simulator, needs your test.** WS1-4 from crouch (release down) and the first 5 rising
    frames; SS.1 and SS.3 with neutral + button in either sidestep (they start on frame 9).
14. **Running 2 hit-grab** — **built; works in the simulator, needs your test.** It grabs on any hit (standing, crouching or airborne) and never on block.
    Decided by the user; Wavu lists it as airborne only. It is a mid, so low block doesn't stop it. f+2 becomes a throw on a front standing hit only.
15. **Backsway 3,2,1** — **built; works in the simulator, needs your test.** Ends in the bound on a normal hit; pressing 2 early now works too.
16. **Tekken-style training opponent** — **built; works in the simulator, needs your test.** `Projects\TekkenDummy`, a copy of FightMan (the
    original is untouched). Every option below was played against Paul. Rebuild with `05_generate/tools/build_dummy.py`.
    - **Tech** (first 8 frames on the ground): u in place, 1 or 2 left, 3 or 4 right, f forward, b back roll. Paul has the same (item 17).
      The editor's Tech menu now offers all four; "Tech back" is the tech in place.
    - **Lying face up:** u stand, 1 / d+1 side rolls, f / b rolls, 3 low kick, 4 mid kick, d+4 toe kick, u then 3 / 4 rising kicks,
      f+3 / f+4 and b+3 / b+4 kicks after a roll, f+1+2 cross chop, 3+4 spring kick. **Face down:** u, 3, 4.
    - **Standing:** 1; 1,2; 1,2,1; 1,2,4; 2; 3; 4; df+1; f+2; df+2 and uf+4 launchers; d+3; d+4; db+4; df+4; b+4; ws4; 1+3 and 2+4 throws.
      Mostly FightMan's own moves on Tekken buttons, so their frame data is FightMan's; the floor kicks have Tekken's.
    - **Missing:** throw breaks (no engine setting found), low parry, back-turned and side throws.
17. **Paul's wakeup options** — **built; works in the simulator, needs your test.** The same techs, floor kicks, rolls and roll kicks as in item 16,
    face up and face down, for when Paul is knocked down. Checked: stand guard blocks the mid kick and not the low ones, crouch guard the reverse.
    Holding down now stays down (it used to roll). Tekken damage scaled by 100/190. They are not in the Move List panel.
18. **The user's list of 2026-12-26** — ten items, all built; causes, fixes and status are in `paul_edit_list.md`.

## Defaults that may need tuning
`STRING_DELAY = 8`, `MULTI_LENIENCY = 3` (gen_fe), `THROW_REACH = 0.45`, `THROW_MIN_RANGE = 1.1` m, input buffer
`16-input_buffer.ferules` frames = 15 (FightMan's).
