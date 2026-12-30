# Project Justice damage and health

## 1. Health, damage and stun

**Reported full health is 200 points for every fighter.** The Japanese
[defense test](https://seesaawiki.jp/justice/d/%CB%C9%B8%E6%CE%CF) and
[glossary](https://seesaawiki.jp/justice/d/%CD%D1%B8%EC%BD%B8) agree.
These are community sources from the same wiki, accessed 2026-12-30.
The test describes how players measured damage. It gives no procedure for
establishing 200 HP or region for the home release. Verification on the
European Dreamcast version remains open.

At default damage level 2 in home training mode, the defense test used
Batsu's crouching light kick > standing heavy punch > forward heavy punch >
Zenkai Kiaidan. Reported totals for that sequence are below. Shares are
calculated from the reported 200 HP.

| Defender examples | Damage | Share |
| --- | ---: | ---: |
| Gan | 54 | 27% |
| Daigo, Boman, Hayato | 56 | 28% |
| Burning Batsu | 58 | 29% |
| Batsu, Zaki, Akira, Powered Akira | 60 | 30% |
| Chairperson, Momo, Hyo, Demon Hyo | 62 | 31% |

These totals compare defenders. One sequence cannot establish universal
defense multipliers or the damage of each hit.

**Combo scaling exists.** The [Hideo guide](https://seesaawiki.jp/justice/d/%B1%D1%CD%BA)
(accessed 2026-12-30, standing light punch and main combo notes) attributes
lower damage on 真・実直拳 after standing heavy punch to starting with two
light punches instead of one. This gives a direction for the change.
The hit at which scaling starts, percentages, floor, rounding and reset
conditions are unknown.

The glossary also describes defense and guts modifiers, with fixed damage
for throws and certain specials and Burning Vigor Attacks. The thresholds,
move list and order of operations are unknown. **Hits to KO are unknown**
even for repeated isolated jabs. A training combo total cannot establish
how much the same sequence takes at low life. Stun is outside this test.

## 2–5. Guard, throws, meters and movement

See [existing observations](format.md) for chip, Tardy Counter, landing
damage and meter. Keep these events separate when measuring ordinary hits.

## 6. FightingEngine and fairness

[Current settings](damage_rules.json) assume 100 original HP and 100%
damage on every hit. Keep them provisional. [Disc comparisons](format.md)
suggest training points approximate raw damage divided by 0.7 and rounded
(e.g. 7 becomes 10). This is a sample fit. Changing only the denominator
to 200 would mix raw and displayed units.

If training points match health loss, the [fairness formula](../../_shared/fairness/README.md)
maps the measured 60 to 30 of the engine's 100 HP before factors.
Use that as a defender check for Zaki and both Akiras. Batsu's attack
does not calibrate their offensive combos. No implementation or simulation
was tested here.

## 7. How to resolve the open numbers

1. Record version, region, damage level and defender. Repeat the Batsu
   test from full life. In a versus round count isolated identical hits
   through KO, allowing recovery between hits. Record bar loss per hit
   and compare with training points. Use a verified fixed-damage move
   as a control and account for overkill on the last hit.
2. Record Hideo's finisher alone and after each starter above. Log cumulative
   damage at each impact and subtract adjacent readings. Repeat at matched
   remaining health and vary starter damage at equal hit count to separate
   hit count, prior damage and guts. Check landing damage separately.
3. Validate the resulting rule on held-out Zaki and Powered Akira combos
   before changing units, the curve or fairness factors.
