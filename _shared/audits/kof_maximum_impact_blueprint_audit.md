# KOF Maximum Impact blueprint audit

> Historical review. Use revision `485f283` for the cited source lines. See the [technical audit](docs_technical_audit.md) for later changes.

**Review decision** — The reviewed material does not yet give a new author a reproducible build and test path. Scope covers `_shared/game_blueprints.md`, the two game pages cited below and tool module documentation only. References use repository-relative paths and one-based lines. Findings concern documentation only. No linked documents, game data or implementations were inspected. Simulator results are attributed to the documents. No tests were run.

Ranks 1–10 give the recommended order across groups. P1 affects implementation or verification directly. P2 affects completeness and navigation. Contract references below use line numbers in `_shared/game_blueprints.md`.

## Controls

**4 · P1 — Define command notation and input tolerance** (contract 19, 43–48). `games/kof_maximum_impact/game.md:7–8` lists buttons. `games/kof_maximum_impact/system_mechanics.md:121–123,130–138,149–152,204` uses f, df, repeated directions and chords, gives a hop threshold and says early inputs are remembered. It gives no general direction key, double-tap interval, chord tolerance or early-input buffer duration. Define the symbols and mark each unresolved window unknown until frame-spaced inputs establish its boundary.

## Mechanics

**1 · P1 — Resolve the throw-break instruction** (contract 22, 30–37). `games/kof_maximum_impact/system_mechanics.md:107,202` gives native same-button breaks with 16/10-frame windows, refers to a shared build rule, then labels same-button breaks built. An author cannot tell which inputs and windows the shared rule preserves. Separate native and build values for HP and HK, marking unverified build fields unknown. Include a wrong-button case and the last accepted and first rejected frames.

**5 · P1 — Specify power at round boundaries** (contract 23). `games/kof_maximum_impact/system_mechanics.md:110–115,171–174,203` describes capacity, gains, first-hit stock, spending and health reset. It leaves starting power, stock carryover and partial-stock reset unspecified. Record each separately or mark unknown pending observations at match start and across a round ending with fractional power.

**9 · P2 — Complete match outcomes** (contract 25). `games/kof_maximum_impact/game.md:7` identifies one-on-one play. `games/kof_maximum_impact/system_mechanics.md:171–178` covers health, options, missions and practice but leaves timeout scoring, ties, double KOs and rematches unclassified. Give each outcome a rule or explicit status, with the result condition needed to settle it.

## Sources

**6 · P1 — Make numeric claims traceable** (contract 15, 32–33, 45). `games/kof_maximum_impact/system_mechanics.md:5–8,16,87` identifies the disc and rounding function but leaves the comparison guide unnamed and gives no specific source for the 15-point gauge, 33-frame break or 300-frame refill. Cite the guide section and the relevant function, table or record for each gauge value. Lines 32–51 show the level of detail already available for slow motion.

## Tool mapping

**2 · P1 — Connect extraction to build inputs** (contract 7–8, 34–35, 46). `games/kof_maximum_impact/game.md:23–29` presents the table tool under victim reactions and describes extraction as running everything. `games/kof_maximum_impact/tools/kofmi_table.py:1–9` documents four outputs and overwrite behavior. `games/kof_maximum_impact/tools/kofmi_system.py:7–13` names three CSV inputs and recipe fields. The handoff leaves unclear when conversion runs, where the recipe lives and how shots.csv relates to kof.shots. Document the invocation order, destination paths, recipe keys and overwrite boundary before advising a rerun.

**8 · P2 — Map reusable mechanics** (contract 39). `games/kof_maximum_impact/system_mechanics.md:197–205` names reaction routes, both_heights(), gauges and projectile blocks without linking to `_shared/mechanics_catalogue.md`. Link reusable rows to verified entries and distinguish fighter-specific settings. Catalogue coverage was outside scope.

## Tests

**3 · P1 — Give repeatable checks per rule** (contract 36–37, 46). `games/kof_maximum_impact/system_mechanics.md:193–214` defines built through Terry simulator play. The counter example gives 6 becoming 9 but no setup, command, case identifier or outside-window control. Supply a runnable case or written procedure per row. For counters, use the same six-damage hit inside and outside the window and expect nine and six respectively, with other modifiers held constant.

**7 · P2 — Reconcile dated simulator coverage** (contract 15, 36). `games/kof_maximum_impact/tools/kofmi_system.py:5` lists wall stagger as missing on 28 December. `games/kof_maximum_impact/system_mechanics.md:194,210–211` reports simulator coverage on 29 December. Label the earlier list historical and point to one dated status table with evidence for each later result.

## Accessibility

**10 · P2 — Make the entry page usable for hand extraction** (contract 43–46). `games/kof_maximum_impact/game.md:3,29,53–54` gives filenames as plain code and names the extractor without a working directory or success check. `games/kof_maximum_impact/tools/kofmi_extract.py:1–9` says failed steps are logged while others continue. Link the destinations and tell readers to inspect SUMMARY.txt for failures before using outputs.

## Unknowns

The following are proposed documentation edits only. Each addresses one or more ranked gaps.

1. **Add a start-here box** (2, 10). Link the extraction and mechanics pages. From `games/kof_maximum_impact/tools/`, show `python kofmi_extract.py GAME.iso OUTPUT_FOLDER te`, explain the placeholders and list SUMMARY.txt, clips and move tables as expected outputs. Include the failure check.
2. **Add a notation key** (4). Define forward relative to facing, down-forward, simultaneous buttons and repeated directions. Keep timing fields explicitly unknown where the text supplies no number.
3. **Expand the open-points list** (1, 5, 9). `games/kof_maximum_impact/system_mechanics.md:215–217` collects options, juggle limit and uncertainty marks. Add columns for affected decision and closing evidence per contract 47–48. For example, the unresolved clock rate at line 173 blocks timer conversion only. Record elapsed frames over several displayed ticks at a fixed setting to resolve it.