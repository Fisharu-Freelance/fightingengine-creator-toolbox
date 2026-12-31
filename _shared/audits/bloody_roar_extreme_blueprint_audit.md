# Bloody Roar Extreme blueprint audit

> Historical review. Use revision `485f283` for the cited source lines. See the [technical audit](docs_technical_audit.md) for later changes.

Benchmark: `_shared/game_blueprints.md`, Completeness contract, Human and agent access and Review gate. Only the two game documents and tool documentation were assessed. Findings concern documentation coverage. No runtime checks were performed.

Rank runs across categories. P1 affects implementation choices, P2 affects coverage or verification, P3 affects navigation.

## Mechanics

1. **P1 · Command cancel timing** — `games/bloody_roar_extreme/system_mechanics.md:95,133` places the cancel after active frames with no hit check found, then describes a built cancel on contact. Separate the original reading from the engine route. Record the earliest transition on hit, block and miss, leaving unverified cases unknown.
2. **P1 · Wall wear** — `games/bloody_roar_extreme/system_mechanics.md:105,128,145,180–182` gives both 2 and 5 for wear per damage. Section 9 identifies 5 as provisional. Distinguish the proposed setting from reported Alice behavior and keep original segment strength and wear unknown until stage evidence resolves them.
3. **P1 · Hyper Burst eligibility** — `games/bloody_roar_extreme/system_mechanics.md:86,125,144–148` reports no hit-stun route in §7, then describes a same-game receiver route in §8. Specify standing hit stun, flight, spin and grounded hits separately for same-game and mixed opponents. Mark unresolved combinations unknown.

## Controls

4. **P2 · Input notation and tolerance** — `games/bloody_roar_extreme/game.md:11,42–43` names buttons and action offsets. `games/bloody_roar_extreme/system_mechanics.md:78,83,172` uses short motions and chords. `games/bloody_roar_extreme/tools/make_table.py:7–8` shows spaced input. Supply a facing-relative direction key, distinguish sequence from chord and state whether motion gaps and simultaneous-button tolerance are known.

## Sources

5. **P2 · Match settings** — `games/bloody_roar_extreme/system_mechanics.md:7–10,106–108` gives a program address for wall settings but only a generic code tag for timer choices. Round carryover cites a pooled guide tag beside a user decision. Attach the timer location and specific carryover passage or mark the locators unknown.

## Tool mapping

6. **P2 · Authoring handoff** — `games/bloody_roar_extreme/game.md:24–32` lists extraction outputs. `games/bloody_roar_extreme/tools/make_table.py:6,16–17` names final flags and string columns, while `games/bloody_roar_extreme/system_mechanics.md:95–96,133` uses cancel, press_until and next_starts. `games/bloody_roar_extreme/tools/bre_system.py:1–5` identifies the recipe hook. Map each extraction field to its final file, column and timing origin. Flag unverified conversions.

## Tests

7. **P2 · Throw-break checks** — `games/bloody_roar_extreme/system_mechanics.md:61–63,121,132` gives a timed Just Defend example but no equivalent throw-break test. `games/bloody_roar_extreme/tools/check_moves.py:1–5` documents move selection and hit outcomes. Specify presses just inside and outside the ten-frame window and a wrong-first-press case. Separate expected native outcomes from the shared engine rule and label unrun tests.

## Accessibility

8. **P3 · Finding checks by hand** — `games/bloody_roar_extreme/game.md:4,32,54–59` points to extraction and rules without directing readers to the two checks. `games/bloody_roar_extreme/tools/check_moves.py:1–5` and `games/bloody_roar_extreme/tools/compare_wiki.py:1–7` give relative commands for different tasks. Identify the working directory, prerequisites and expected output beside each command.

## Unknowns

9. **P2 · Open list misses rule gaps** — `games/bloody_roar_extreme/system_mechanics.md:57–64,105–108,184–186` covers throw startup and escapes, wall options and timer choices. Throw range, throw invulnerability and timeout tie resolution lack a rule or explicit status. Add separate unknowns with closure evidence such as reach values, state immunity flags and equal-health timeout observations. Defer only those decisions.

## Three documentation-only quick wins

- **Mechanics · #2** Cross-reference §9 from §7 and label 2 as the conflicting example pending reconciliation. Keep 5 explicitly provisional.
- **Tool mapping · #6** Add a handoff table to game.md listing the five CSV outputs, the four explicitly named by the builder docstring and the sheet.system and sheet.bre recipe fields.
- **Accessibility · #8** Link both checks from game.md with a repository-root command for each. Describe simulator move selection separately from saved-page discrepancies.