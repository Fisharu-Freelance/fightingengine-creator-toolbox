# Next steps
Written 29 December 2026, after QA 3.2. Order of the work; what each item means is in `open_items.json` (same ids), what a fighter lacks in its `edit_list.md`. Take the first unfinished line. Cross it out here when it is done.

## Governing priority: The Creator Toolbox

This project is primarily a reliable Creator Toolbox for other people to implement their own assets and ideas in FightingEngine easily. The roster is primarily a functional test suite and a set of fast, accurate plug-and-play examples; it is not the project's main product. Until the practical Creator Toolbox priorities below are finished, do not spend time on unrelated fighter additions, game research, polish, or experiments. An item may proceed only if it directly improves another person's ability to create, build, test, customize, or share a FightingEngine project.

The gate closes when the fresh-PC workflow, complete and accessible Game Blueprints, a manually verified no-AI workflow, Training Dummy validation, editor checklist path, move-picker prototype, reusable legal prototype assets, and UI customization are usable and documented. The run sheet is `_shared/fresh_user_no_assets_test.md`. Game Blueprints come before prototype build work: the prototyper must be able to consume a game's controls and mechanics without rediscovering them.

**Rules for the order:** faults the user finds come first; then the six fighters looking 100 % right, Paul before everybody; then new fighters.

## 0. Until the usage reset (2 January 2027, 19:00 UTC)
- User: plays QA 3.2 and ticks the checklists (Q1). Drive E: space was freed. ~~Names Donald's moves (O1)~~ done 30 Dec.
- Claude: only small answers.

## 1. QA 3.3: faults and loose ends
1. Everything the user finds in QA 3.2.
2. ~~Throw breaks from the side, crouching and in the air~~ done 29 Dec (air throws were faulty, repaired in QA 3.2; look at them). Zaki's chain in the air: look at it.
3. Paul: counter-hit d+1+2 into a second one; P4 trap after a tech; P2 Heat wall setup.
4. Small ones: A2 Alice's last somersault hit, Z3 Tardy Counter damage, O2 Donald's apple.
5. Combos that don't connect: A1 Alice, then Zaki and Akira (original routes), Q2.

## 2. QA 4: the six look right
1. P1 Paul's face: one clip first. It decides how faces are done for everybody.
2. P5 Paul's red gi from Tekken 3.
3. Z2 Zaki's fan, Z5 hands of Zaki and Akira.
4. A4 Alice's fingers, face, hair, clothes.
5. T1 Terry's cap, hair and jacket; T2 his blasts.
6. Moves still missing: Z1 charged fans, Z4 aimed Skull Slice, P3 the dummy's side and back throws.

## 2b. Jessica, our own fighter
The free test fighter: KOF-like rules, nothing from a game. Plan and open questions: `characters/jessica/plan.md`. First step: the KOF rules on FightMan's body without game files. Proposed place: after section 1; the user decides.

## 2c. Prototype a character (idea of 29 December)

A page to pick a new fighter's moves from clips, then one command for a rough playable version. Concept and order: `_shared/prototype_a_character.md` (item U2). Tasks 1–5 are implemented and independently checked; the browser checklist for `picker.html` remains a manual owner check. The trial with Paul can start any time; the build needs J1. Split into tasks for cheap models, each with a test: `_shared/prototyper/README.md`.

## 3. Skullomania
Built by the other Claude (S1). Joins the package when his own list is done; he may come before or after QA 4.

## 4. Virtua Fighter 4 Evolution
~~N1 rules of the game~~ done; N2 Wolf (one thin slice first), then N3 Aoi and N4 Lei-Fei with the same readers. N4's stance table is in `characters/lei_fei/stances.md`; the character build still waits for Wolf's readers.

## 5. Later, the user picks
N6 another Bloody Roar fighter (cheapest, the readers exist), N5 Steve, N10 research, then N7 Ryu or Ken, N8 an sfIII fighter, N9 Hugo.

## 6. A finished game online (the user wants options, later)
FightingEngine's license (1.0): games, match packs, characters and stages may be published and sold, if you have the rights to everything in them; editor and player may not be included without written permission, so players install FightingEngine themselves. Online play is switched off in 0.1.0.
Choices when the time comes: (a) match pack on itch.io or GitHub Releases, (b) the same with an own page (GitHub Pages) for guide, pictures and news, (c) ask FightingEngine for permission to include the player. Decide first: original fighters and stages, or permission of the owners. Hosting doesn't solve the question of rights.

## In between, good for free Hermes models or helpers
~~N1, N10, T3, Z6, Q4, N4 (table of stances only)~~ completed and checked. J3 remains queued; Q3 was answered 29 Dec with first repairs made. Check every result before use.

## Current high-priority state

- **Creator Toolbox gate:** all work below is prioritized over unrelated character work. The practical sequence is Q3, Game Blueprints, Q5/Q6, Q1, J1/J2/J3, U2, then U1. U2 tasks 1–5 now pass their automated checks; manual browser verification is still open. Q6 is implemented and simulator-verified: the free Training Dummy now has throw, launcher and getting-up-kick drills; editor verification is still open. J1 now has a FightMan-based Jessica thin slice with buttons, Harbor Rush, hop, run and a bounded Tidal Break; simulator checks pass, while editor verification and the full three-punch super remain open. Blueprint audits exist for KOF Maximum Impact, Bloody Roar Extreme, sfIII, and Street Fighter IV; documentation gap closure is in progress. Work on other open items only when it unblocks one of these. Blueprint work must cover controls, health/damage, guard, throws, meters/forms, movement/reactions, match rules, move data, source/tool mapping, tests, and explicit unknowns.
- **Paul:** P1 face work is the highest visual priority; P4, P2 and P3 are the next engine checks after the smoke baseline is stable. The full Paul regression has 597 unchanged results. The curated smoke CLI bug was fixed in `258b365`; the corrected smoke run is in progress.
- **Alice:** A2 has a documented suspected string-table mismatch but still needs an engine/editor confirmation; A3 remains unresolved because the original wall-strength values are not available in the repository's extracted data.
- **Terry:** T1 is documented as an unresolved `PlayerItemTaskProcCap` gap; T2 remains the next independent Terry implementation/research item.
- **New characters:** N2 Wolf is the next VF4E build; N3 Aoi and the rest of Lei-Fei wait for the shared readers.
- **Hands-on QA:** Q1 and Q5 require the user's editor testing and cannot be closed by simulator output alone.
