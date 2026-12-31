# sfIII (Street Fighter III: 3rd Strike) blueprint audit

> Historical review. Use revision `485f283` for the cited source lines. See the [technical audit](docs_technical_audit.md) for later changes.

**Review gate open.** The capture guide identifies a revision and a manual workflow. The rules document still asks authors to research the rules. An author cannot yet configure or verify a faithful fighter from these documents alone.

Evidence key (line numbers are one-based)

- Contract — `_shared/game_blueprints.md`, especially Player-facing rules, Implementation contract, Human and agent access and Review gate.
- G — `games/street_fighter_3_third_strike/game.md`, including the tool documentation at lines 9–23.
- S — `games/street_fighter_3_third_strike/system_mechanics.md`.

Documentation only. No game-local tools directory was present. Linked resources and other files were outside this review. G3 reports source review only. Missing documentation leaves implementation and test status unknown. Priority 1 blocks faithful configuration or verification of the affected rule. Priority 2 improves coverage and navigation.

## Controls

**1 · Priority 1 — Define playable inputs.** G23 names LP/MP/HP and LK/MK/HK as checks. S9 and S12 prompt for guard and movement. Neither supplies directional notation, guard inputs, movement commands, simultaneous presses or leniency. Record revision-specific input traces and mark unverified actions unknown (player rule 1).

## Mechanics

**2 · Priority 1 — Specify defence and throws.** S9–10 list topics. G21 requests parry observations and both throw actors through release. Guard levels, parry timing, throw range, startup, escape windows and invulnerability lack outcomes. Verify boundaries with paired input and outcome logs before configuring these states (rules 3–4).

**3 · Priority 1 — Specify damage and resources.** S8 and S11 contain prompts. G23 leaves life, Super Art selection and meter unresolved. Capture health and stun changes, combo scaling, resource gain, costs, caps and round resets under named conditions. Whether custom damage rules are needed remains unknown (rules 2 and 5).

**4 · Priority 2 — Separate reactions and match rules.** S12 combines movement, walls, rounds and clock. G20’s launcher capture does not establish juggle limits, wake-up options, stage boundaries or win conditions. Document each outcome or applicability from matching revision observations and match settings (rules 6–7).

## Sources

**5 · Priority 1 — Trace move values to evidence.** G7 identifies Japan 990512 NO CD, `sfiii3nr1`. G14–15 flag uncertain timing and incomplete cancel evidence. G23 specifies inclusive target frames starting at 1 and 60 fps clips. Source timebase, active and recovery counting, advantage and cancel windows remain unknown. Cite a move-specific record and frame sequence beside each value before converting it (rule 8).

## Tool mapping

**6 · Priority 1 — Connect observations to build files.** G13–15 distinguish MAME PNGs from FBNeo overlays and reference-only data. G22–23 describe manual transcription and importer limits. S13 gives no per-rule setting, destination file, support status or reusable mechanic link. Map each verified observation to its exact character or stage path and field, with a link to `_shared/mechanics_catalogue.md` where applicable. Keep unsupported and unknown distinct (Implementation contract).

## Tests

**7 · Priority 1 — Define pass criteria per rule.** G21–23 propose comparisons for four clips. S13 lacks rule-specific cases. Document setup, inputs, sourced expectation and result status. For example, once a parry boundary is established, compare inputs at the boundary and one frame outside under identical conditions. Leave expected outcomes unknown pending evidence (review gate 5).

## Accessibility

**8 · Priority 2 — Make the rules reachable and searchable.** G17–23 link to capture and spec guidance without a direct link to S. S8–14 use numbered prompts and omit dedicated controls and move-data headings. Add navigation and stable headings so authors can locate the relevant rule from the entry page (Human and agent access).

## Unknowns

**9 · Priority 2 — Track what closes each open point.** G7 leaves local path, emulator version and fighter unknown. G23 leaves timing and gameplay values unresolved. S14 is an empty open-points prompt. Distinguish setup details needed to reproduce captures from timing evidence needed for conversion. Keep each blocker local to its affected step (review gate 6).

## Three documentation-only quick wins

1. **Accessibility** — Add a relative link to `system_mechanics.md` beside G7 and turn S’s prompts into searchable section headings.
2. **Tool mapping and tests** — Under S13 add a table for rule, source, engine setting, destination path, status, test and expected outcome. Use explicit unknowns for unverified entries.
3. **Unknowns** — Populate S14 from G7, G14–15 and G23 with columns for open question, affected step and evidence needed. Keep private setup details local.
