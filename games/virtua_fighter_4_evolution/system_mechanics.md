# Virtua Fighter 4 Evolution (US PS2, SLUS-20616) system mechanics

DONE-013 covers Wolf, Aoi and Lei-Fei. These are source findings for an import. No disc tables, PS2 measurements, simulator runs or editor tests were available for this pass.

## Evidence and notation

Sources accessed 2026-12-30. M documents player-visible rules. G and T are community references for Evolution. Check their timing against the US disc before setting constants.

- M — [Sega PS2 manual, mirrored PDF](https://db.hfsplay.fr/files/2019/09/02/Virtua_Fighter_4_-_Evolution_WpvqV87.pdf), basic controls and actions, Arcade, Training, Options and character lists. See [manual notes](format.md#rules-from-the-us-manual) for input examples and US page references.
- G — [VFDC Evolution glossary](https://virtuafighter.com/view.php?file=vf4evo_glossary.php&section=vf4), entries named below. One frame is 1/60 second (Frame).
- T — [VFDC Evolution counter attack tables](https://virtuafighter.com/view.php?file=vf4evo_counter_tables.php&section=vf4), opening speed classes.

P, K and G mean punch, kick and guard. Plus means simultaneous. Forward and back follow facing. A comma separates taps (M, controls).

## Health, damage and combos

- **Energy.** Each player has an adjustable maximum. Zero loses the round (M, Options and Arcade). Default maximum, regeneration, chip, damage rounding and any minimum damage remain open. Record the Energy settings with every sample.
- **Hit reactions.** Distinguish a normal hit, a hit during opposing attack startup and a hit during recovery. The latter two increase damage and can change the reaction. Late recovery can count as normal. Keep jolt, stagger and knockdown separate. Rapid direction and button inputs shorten stagger (G, Counter hit, Recovery counter hit, Hit effect and recovery from stagger, M, Stagger Mark). Multipliers, cutoff frames, stun durations and reduction per input are open.
- **Combo transitions.** A float permits airborne follow-ups. Once down, only use attacks eligible against a grounded target. A slam can deny recovery and leave a down attack available (G, Float, Down attack and unrecoverable falls). Record each move's result separately on standing, crouching and airborne opponents. A listed string alone does not establish guaranteed hits. Cancel windows, juggle gravity, weight effects, scaling by hit number and combo limits are open.
- **Punish checks.** T gives the following advantage thresholds after blocking, assuming reach and a valid target. These measure when a response is guaranteed. They do not specify individual active frames, guard stun or escape duration.

| Response | Advantage needed (frames, T) |
|---|---:|
| High or low throw | 8 |
| Aoi standing P (fast class) | 11 |
| Lei-Fei standing P (medium class) | 12 |
| Wolf standing P (slow class) | 13 |

## Guard, evade and throws

| Situation | Documented behavior | Open measurements |
|---|---|---|
| Guard | Hold G standing for high and mid. Crouch with down + G against lows. Most lows beat standing guard. A guard break can stagger a blocker (M, basic actions, G, High guard and Guard break). | Guard transition frames, exceptional levels, block stun by move |
| Reversal or deflection | Match the incoming attack. Aoi distinguishes limbs. A deflection can stagger the attacker (M, special actions and Aoi pp. 43–44). | Accepted attacks and timing per command |
| Evade | Tap up or down. Timing during strike startup and direction relative to a spinning attack determine success. Success gives a quicker evade with brief invulnerability. P+K+G during evade triggers a fighter-specific attack (M, basic actions, G, Successful evade). | Success window, failed evade recovery, tracking side and attack cancel frames |
| Throw | P+G for the basic throw. Guard and evade are vulnerable. Beginning a strike beats ordinary throws (M, basic actions, G, Throw). Use the 8-frame check above. | Range, exact startup convention, active frames and catch exceptions |
| Escape | For neutral use P+G. For a directional throw press its final direction together with P+G. A successful escape avoids damage. Some throws are exceptions (M, Throw Escape, G, Throw escape). | Earliest and latest inputs, buffered alternatives, side, rear, low and chain eligibility |

Test Wolf's standing, crouching-target, side and rear throws separately (M, pp. 29–30). For Aoi record each chain branch and its escape independently (M, pp. 43–44).

## Movement, falling and getting up

1. Double tap forward or back to dash, or the corresponding down diagonal twice for a crouch dash. Tap forward then hold forward to run. Hold up with P or K for a jumping attack. G or a direction turns a back-facing fighter around (M, basic actions). Distances, input windows and airborne frames are open.
2. On a recoverable fall press P+K+G just before contact to avoid a down attack. Exact contact can give faster recovery and prevent landing damage from certain throws or reversals (M, Recovery, G, Exact recovery). Keep a per-move recovery flag. Air control, roll directions and frame windows are open.
3. If still down, P or G speeds rising. K gives a mid rising attack and down + K a low. The opponent can use up + P for a down attack (M, basic actions and [disc notes](format.md)). Measure face-up and face-down delays, vulnerability and kick startup separately.
4. Wall impacts can add damage. A broken section can permit ring-out (M, stages, disc notes). Wall durability, impact thresholds and damage are open.
5. KO, ring-out or more remaining energy at timeout wins. Simultaneous KO or tied energy at timeout gives both players one credit each. At mutual match point a draw leads to sudden death with very little energy. M assigns another draw to the CPU or starting player. Match count and clock are adjustable (M, Arcade and Options). Defaults and sudden-death energy are open.

## Meters and stances

M lists no shared spendable gauge for these three. Leave meter gain and costs unset pending disc checks. Model Aoi's Tenchi In'you and Lei-Fei's five listed stances (Hai Shiki, Bokutai, Dokuritsu, Nehan and Koko) as states with their own available moves (M, pp. 43–46, disc notes). Verify transitions on hit, guard, miss and interruption. No separate transformation established.

## FightingEngine build and verification order

All VF4E mappings below are untried. Follow the [character guide](../../_shared/new_character.md) and [stage 6 contract](../../06_mechanics/CONTRACT.md). Apply the same rules to the test opponent.

1. Reset PS2 Options and record defaults. In Training log single-hit and cumulative damage, frames and escape prompts (M, Training). Compare P, a launcher and a throw. Bound full energy using known damage totals immediately before and at KO. Once verified, scale raw damage by 100 divided by full energy for the project. Preserve raw totals to check rounding.
2. Bind P/K/G. Try the guide's state guard with `guards_by = state` and `holds_guard = stand` or `crouch` until release. Check all three heights. Test each T threshold and one frame below it. Sweep neutral and directional escape timing one frame at a time with wrong-direction controls.
3. Compare both evade directions against straight and spinning attacks. Repeat a launcher and identical follow-ups on all three targets. Log hit index, damage, height, landing frame and first actionable frame with and without recovery. Repeat at a wall and an open edge.
4. Test prone attacks, rising kicks, stance exits and timeout ties on a scratch project. Add one regression per supported rule and check by hand in the editor. Document engine exceptions in the fighter README.
