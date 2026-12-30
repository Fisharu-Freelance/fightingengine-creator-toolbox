# Next steps
Written 29 December 2026, after QA 3.2. Order of the work; what each item means is in `open_items.json` (same ids), what a fighter lacks in its `edit_list.md`. Take the first unfinished line. Cross it out here when it is done.

## Governing priority: The Creator Toolbox

This project is primarily a reliable Creator Toolbox for other people to implement their own assets and ideas in FightingEngine easily. The roster is primarily a functional test suite and a set of fast, accurate plug-and-play examples; it is not the project's main product. Until the practical Creator Toolbox priorities below are finished, do not spend time on unrelated fighter additions, game research, polish, or experiments. An item may proceed only if it directly improves another person's ability to create, build, test, customize, or share a FightingEngine project.

The gate closes when the fresh-PC workflow, complete and accessible Game Blueprints, a manually verified no-AI workflow, Training Dummy validation, editor checklist path, move-picker prototype, reusable legal prototype assets, and UI customization are usable and documented. The run sheet is `_shared/fresh_user_no_assets_test.md`. Game Blueprints come before prototype build work: the prototyper must be able to consume a game's controls and mechanics without rediscovering them.

**Rules for the order:** faults the user finds come first; then the six fighters looking 100 % right, Paul before everybody; then new fighters.

## 0. Until the usage reset (2 January 2027, 19:00 UTC)
- User: plays QA 3.2 and ticks the checklists (CT-007). Drive E: space was freed. ~~Names Donald's moves (DONE-015)~~ done 30 Dec.
- Claude: only small answers.

## 1. QA 3.3: faults and loose ends
1. Everything the user finds in QA 3.2.
2. ~~Throw breaks from the side, crouching and in the air~~ done 29 Dec (air throws were faulty, repaired in QA 3.2; look at them). Zaki's chain in the air: look at it.
3. Paul: counter-hit d+1+2 into a second one; CH-004 trap after a tech; CH-002 Heat wall setup.
4. Small ones: CH-006 Alice's last somersault hit, CH-015 Tardy Counter damage, CH-012 Donald's apple.
5. Combos that don't connect: CH-007 Alice, then Zaki and Akira (original routes), CT-012.

## 2. QA 4: fresh-install Creator Toolbox release candidate
1. Start from a clean Windows user or snapshot and a fresh checkout; record versions and machine capacity.
2. Run the repository preflight, `.\\pipeline`, and `.\\pipeline system --measure` without applying settings.
3. Build and manually open the Training Dummy, then run the documented checklist and label simulator/editor evidence separately.
4. Use one legally owned, fresh source asset set through the selected game's extract, normalize, spec, build, and editor path.
5. Delete generated output and rebuild from retained source/spec inputs; record any difference.
6. Run the prototype/no-assets path, relevant regression checks, and the submission safety dry run.
7. Close QA4 only when every matrix row has evidence and no manual, clean-machine, editor, or legal gate is blocked.

## 2b. Jessica, our own fighter
The free test fighter: KOF-like rules, nothing from a game. Plan and open questions: `characters/jessica/plan.md`. First step: the KOF rules on FightMan's body without game files. Proposed place: after section 1; the user decides.

## 2c. Prototype a character (idea of 29 December)

A page to pick a new fighter's moves from clips, then one command for a rough playable version. Concept and order: `_shared/prototype_a_character.md` (item CT-001). Tasks 1–5 are implemented and independently checked; the browser checklist for `picker.html` remains a manual owner check. The trial with Paul can start any time; the build needs CT-008. Split into tasks for cheap models, each with a test: `_shared/prototyper/README.md`.

## 3. Skullomania
Built by the other Claude (CH-019). Joins the package when his own list is done; he may come before or after QA 4.

## 4. Virtua Fighter 4 Evolution
~~DONE-013 rules of the game~~ done; CH-020 Wolf (one thin slice first), then CH-021 Aoi and DONE-014 Lei-Fei with the same readers. DONE-014's stance table is in `characters/lei_fei/stances.md`; the character build still waits for Wolf's readers.

## 5. Later, the user picks
CH-023 another Bloody Roar fighter (cheapest, the readers exist), CH-022 Steve, CH-027 research, then CH-024 Ryu or Ken, CH-025 an sfIII fighter, CH-026 Hugo.

## 6. A finished game online (the user wants options, later)
FightingEngine's license (1.0): games, match packs, characters and stages may be published and sold, if you have the rights to everything in them; editor and player may not be included without written permission, so players install FightingEngine themselves. Online play is switched off in 0.1.0.
Choices when the time comes: (a) match pack on itch.io or GitHub Releases, (b) the same with an own page (GitHub Pages) for guide, pictures and news, (c) ask FightingEngine for permission to include the player. Decide first: original fighters and stages, or permission of the owners. Hosting doesn't solve the question of rights.

## In between, good for free Hermes models or helpers
~~DONE-013, CH-027, DONE-016, DONE-017, DONE-018, DONE-014 (table of stances only)~~ completed and checked. CT-010 remains queued; CT-002 was answered 29 Dec with first repairs made. Check every result before use.

## Current high-priority state

- **Creator Toolbox gate:** QA4 is now the release-candidate campaign and takes priority over unrelated character work. The practical sequence is CT-013's clean-machine run, fresh owned-asset import, rebuild, safety, and editor evidence; then any failures feed CT-002, Game Blueprints, CT-003/CT-004, CT-007, CT-008/CT-009/CT-010, CT-001, and CT-011. The QA4 documents are `_shared/qa4_fresh_install_runbook.md`, `_shared/qa4_creator_toolbox_import.md`, and `_shared/qa4_release_candidate_matrix.md`. The repository preflight is static only; manual, clean-machine, editor, and legal gates remain open until the owner runs them. Work on other open items only when it unblocks QA4. Blueprint work must cover controls, health/damage, guard, throws, meters/forms, movement/reactions, match rules, move data, source/tool mapping, tests, and explicit unknowns.
- **Paul:** CH-001 face work is the highest visual priority; CH-004, CH-002 and CH-003 are the next engine checks after the smoke baseline is stable. The full Paul regression has 597 unchanged results. The curated smoke CLI bug was fixed in `258b365`; the corrected smoke run is in progress.
- **Alice:** CH-006 has a documented suspected string-table mismatch but still needs an engine/editor confirmation; CH-008 remains unresolved because the original wall-strength values are not available in the repository's extracted data.
- **Terry:** CH-010 is documented as an unresolved `PlayerItemTaskProcCap` gap; CH-011 remains the next independent Terry implementation/research item.
- **New characters:** CH-020 Wolf is the next VF4E build; CH-021 Aoi and the rest of Lei-Fei wait for the shared readers.
- **Hands-on QA:** CT-007 and CT-003 require the user's editor testing and cannot be closed by simulator output alone.
