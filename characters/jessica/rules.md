# Jessica's combat rules without game files

Design targets for [the move list and test combos](plan.md). See [CT-008 simulator results](README.md). Give the training opponent the same defensive rules.

## Evidence read 2026-12-30

* [PS2 manual, pp. 10-11](https://www.gamingalexandria.com/ps2/King%20of%20Fighters%20Maximum%20Impact/King%20of%20Fighters%20Maximum%20Impact%20-%20Manual.pdf#page=12)
  describes matching throw buttons, guard exhaustion, counter damage and the one-stock guard counter.
* [Maximum Impact research](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/f0ed97d6696d317ebc01ea326985118d092899fe/games/kof_maximum_impact/system_mechanics.md)
  supplies the numbered sections below from prior US PS2 SLUS-20923 analysis.
  No disc or runtime recheck here. Use 60 fps, frames from 1 and distances in cm.
* [Adapter](../../games/kof_maximum_impact/tools/kofmi_system.py) describes Terry's
  implementation. Jessica choices follow the plan. Assumptions need testing.

## Controls (sections 5-6)

| Input relative to facing | Result |
|---|---|
| 1 / 2 / 3 / 4 on D / F / C / V | Light punch / heavy punch / light kick / heavy kick. All four work standing, crouching and airborne. |
| Forward / back | Walk 5 / 4 per frame. Double forward and hold to run at 10. Release to stop or attack, throw or use a special directly. Double back steps away 190 in 33 frames. |
| Up or up-diagonal | Release within four frames to hop, hold to jump. After down or run use long hop or super jump. Estimated airtime 29 / 34 frames respectively. Fix direction at takeoff. |
| Z / X | Project sidesteps replace the game's light punch + light kick and down variant. |
| Forward / back + 1+3 | Free roll outside guard stun. Forward lasts 30 frames, invincible 1-17. Back lasts 35, invincible 1-19. |

## Power and defense (sections 1, 2, 4)

Start at 0, cap at 300, 100 per stock. Award the first hit's side 100 once
per round. The victim gains half the damage taken. **Assumption** for Jessica
based on Terry is +10 per ordinary landed hit, +5 on special use even on miss,
zero gain for a guard counter. Check odd damage rounding and chip on first contact.
Require and deduct the full cost once on entry, including cancels. Tidal Break
costs one stock, Deep Six two and Red Tide three.

Hold back standing or down-back crouching. Both stop ordinary attacks. Stand
against jump attacks and raw Hammer Elbow. Crouch against d+3, d+4 and Shin
Breaker. No air guard. Standing block stun is 8/10/12/16 frames for
light/medium/heavy/other. Add two crouching. During block stun only, 2+4
counters for 5 damage or directional 1+3 rolls. Either costs one stock.

Start with 15 guard points. **Assumption** deduct one per blocked hit unless
explicitly exempted. At zero, break for 33 frames and push back 60. Follow
the adapter and refill fully 300 frames after the latest block. The original
timer restart is uncertain. Normals do zero chip. Set special chip per move
and leave at least one health.

## Routes and throws (sections 3, 5)

Jessica allows listed chains and cancels on hit or block within authored
windows. Reject whiffs. Check supers before specials before command normals.
Exact windows are open. Maximum Impact uses per-move permissions including
some early whiff cancels. Jessica adds special-to-super routes beyond Terry's.

* Chain 1,1,2 or 3,3,4. Try d+3 into d+1 into Harbor Rush (down, down-back, back + 1 or 2).
* Cancel 2 to forward+2, then Uppercurrent. The chained elbow is faster
  and loses its overhead. Test heavy Harbor Rush into Tidal Break at the wall.
* **Assumption** give a valid close throw priority over raw forward+2, but
  keep the elbow on a cancel. Forward or back + 2 / 4 checks 80 / 70 reach.
  Outside range use the underlying attack. Exclude guarding, stunned, airborne
  and downed targets. Protect for five frames after recovery or guard.
  The game's 16-frame exceptions have no Jessica assignments yet.
* Normal throws start in 5 frames for 10 damage. Anchor Drop uses back,
  down-back, down, down-forward, forward + 1 (6 frames, 16 damage).
  **Assumption** try 140 reach. Apply [project breaks](../../_shared/throw_breaks.md)
  for 20 frames, D or F alone for normal throws, D+F together for Anchor Drop.
  Rear throws and grabbing supers cannot be broken. This replaces matching
  buttons and variable windows by project choice.

## Combo accounting (section 1)

Use Jessica's 100-health draft before fairness adjustment (original game 200).
Apply 100/90/80/70/50%, staying at 50% until the combo ends. Advance on a
change of attack. A multi-hit move uses the current step for its first hit
and the next step for all remaining hits. Round each hit up. Five distinct
attacks of 7 give 7 + 7 + 6 + 5 + 4. Apply 1.5x counter damage only in marked
vulnerability windows. Hit stop is four frames. Standing light/medium/heavy
victims act from frame 14/16/20, crouching two later.

Ordinary air hits reset the victim. Launchers such as heavy Capstan Kick
permit follow-ups. No fixed juggle limit was established. Check the plan's
roughly 75% full-power midscreen target and test for easy round-start ring-outs.

## FightingEngine differences and checks (section 8)

* The adapter uses posture-specific variants for either-height guard. Test
  both postures. The game's 300 cm guard trigger and retained guard across
  a cross-up remain unverified in FightingEngine. Slow-motion triggers are unknown.
* The ground wall route checks engine proximity (0.65 m) on the first five
  combo hits. Maximum Impact checks impact within 0.2 seconds and counts wall
  staggers. Use native air wall bounce. These are adapter approximations.
* Use FightMan locally as a stand-in with engine hit, reset and launch reactions.
  Author timing, travel and effects independently. Adapting the full rules without Terry clips
  remains implementation work. Ship no extracted tables, clips or engine assets.
* In a copy without game files test 1 and 2 separately, both Harbor Rush
  strengths on hit/block/miss, tap versus held up, run release and Tidal Break
  (two down, down-forward, forward motions + 2) at 99 and 100 power.
  Compare Terry's regression with its baseline in the equipped workspace.
  Record simulator results separately from editor play.
