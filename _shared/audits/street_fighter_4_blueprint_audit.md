# Street Fighter IV blueprint audit

> Historical review. Use revision `485f283` for the cited source lines. See the [technical audit](docs_technical_audit.md) for later changes.

**Readiness** — The reviewed pages support initial source research. A new author still lacks the rules, build destinations and tests required by the review gate in `_shared/game_blueprints.md` (lines 50–59).

Evidence references use these repository paths and one-based line numbers.

- G = `games/street_fighter_4/game.md`
- M = `games/street_fighter_4/system_mechanics.md`
- T = `01_extract/build_manifest.py` (usage docstring only, lines 1–5)

Scope is limited to those documents and the blueprint contract. Linked sources and other blueprint files were not assessed. G3 reports no game-file or export testing. This audit ran no tests. Implementation and test status remain unknown.

## Prioritized gaps

P0 blocks the named implementation decision. P1 affects verification or navigation. Numbers indicate order within each priority.

### Controls

- **P0.1 — Native input scheme** (player rule 1). G9 identifies six attacks. M9 and M12 prompt for guard and movement. Direction notation, guard input, dash and air actions, simultaneous presses and input leniency remain unspecified. Record the selected build’s control screen and command list, then verify timing windows separately before assigning inputs.

### Mechanics

- **P0.2 — Damage and defence** (rules 2–3). M8–9 list topics. G19 describes table hints. Neither gives health, scaling, counter-hit effects, stun, chip, guard levels or armour rules. Compare single hits, combos, blocks and counters on the same build before setting damage or defence values.
- **P0.3 — Throws, meters and cancels** (rules 4–5 and 8). M10–11 give prompts. G18 leaves paired throws unresolved and G26 requests Focus and meter checks. Document throw range, escape timing, both participants’ states, resource costs and resets, and per-hit cancel conditions from matched scripts or measured sequences.
- **P0.4 — Movement and match rules** (rules 6–7). M12 names walls, recovery, rounds and clock without outcomes. G24 leaves travel units unknown. Record movement measurements, knockdown and wake-up options, boundary behavior, win conditions and training differences before configuring those states or stage rules.

### Sources

- **P0.5 — Version and frame conventions** (rule 8). G7 leaves the local edition and patch unknown. G18–19 distinguish Arcade Edition research from Ultra tables with uncertain startup counting. G25–26 specify 60 fps output and inclusive spec frames. Native timing remains unknown. Attach build ID, source row or script path and an observed input-to-active sequence to each timing conversion.

### Tool mapping

- **P0.6 — Rule-to-file mapping** (implementation contract). M13 asks for support status. G25 ends at normalized clips and inventory. For each rule identify the engine setting or code path, exact target character or stage file and field, reusable catalogue entry where applicable, and evidenced status. Leave unsupported conclusions open.
- **P1.1 — Reproducible inventory** (human and agent access). G25 links the manifest tool. T1–5 describe an FModel export folder and outputs `manifest.json` and `missing.md`. Applicability to these exports is unknown. Document the working directory, command and expected inventory only after checking a representative export against the files actually present.

### Tests

- **P1.2 — Per-rule acceptance criteria** (implementation contract). G9 suggests multi-hit cases and G26 links a general two-attack check. M8–14 supply no per-rule fixtures or expected outcomes. Define setup, inputs, expected frames or state changes, source and result status. For the proposed Ryu case, verify hit count and damage per hit against the selected build before fixing expectations.

### Accessibility

- **P1.3 — Entry-point navigation** (human and agent access). G21–26 link several workflow references but omit the local mechanics contract. M4 points readers to another game. Add a direct route from G to M and searchable headings for controls, guard, throws, damage, meters, movement, stage and build mapping.

### Unknowns

- **P1.4 — Open-point tracking** (review gate 6). M14 is a placeholder. G7, G16–19 and G24–26 scatter unresolved items. End the blueprint with a list pairing each unknown with the affected decision and evidence needed to close it. For example, unknown shader equivalence affects material matching only. Compare the selected costume and palette with a reference capture.

## Three documentation-only quick wins

1. **Accessibility** — Add `[System mechanics](../../games/street_fighter_4/system_mechanics.md)` near G7 and turn the prompts in M into searchable headings.
2. **Sources** — Label G25–26 as output conventions and place the native timing and patch unknowns beside them.
3. **Unknowns** — Populate M14 from G’s existing caveats using columns for unknown, affected decision and verification evidence.

These are proposed edits. Existing documents remain unchanged.