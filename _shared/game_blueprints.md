# Game Blueprints

A Game Blueprint is the human- and agent-readable contract for implementing a game's mechanics in FightingEngine. It is not just extraction notes: it must let a new character author choose the right controls, states, mechanics settings, tests, and known limitations without rediscovering the game.

Start with the [master index](../games/blueprints.json). It includes partial research and placeholders. Apply the review gate below before using a blueprint.

## Index version 1

Look up the folder name under `games`. Each field points to a file inside that folder or says `unknown` when there is no guide yet. Read the cited file for the release, evidence and gaps. A reference can cover only part of a topic. In particular, `tests` points to verification plans or results. Check the stated environment and outcome before claiming a pass.

All entries share the repository-relative `output_stages` contracts in pipeline order and the `provenance_boundary` below. The contracts define expected outputs. For available commands and actual outputs, check the game's `adapter.json` and `steps.json` where present.

When adding a game, copy an index entry, update its references and run `python -m unittest discover -s 07_test/tools -p test_blueprints.py` from the repository root. Keep facts in the linked guides. Bump the version when changing field meanings or structure.

## Provenance boundary

Record the release and evidence beside each claim. Distinguish local observations from published research and untested proposals. A local file listing alone establishes neither permission nor compatibility. Use only authorized sources. Keep game files, extracted assets, keys and credentials out of the public repository.

## Blueprint files

Each `games/<game>/` folder is a blueprint. At minimum it contains:

- `game.md` — title, version, platform, notation, source files, formats, extraction tools, scale, frame-data conventions, licensing limits, and the path from source data to character files.
- `system_mechanics.md` — the complete gameplay contract and the FightingEngine mapping.
- `format.md` or `EXTRACT.md` — detailed file formats, extraction commands, and verification steps when the game has local data.
- `knowledge.md` — engine limitations and game-specific implementation findings, kept separate from the general mechanics contract.
- `damage_rules.json` when damage or combo scaling differs from the shared fairness defaults.

## Completeness contract

Before calling a blueprint usable, cover every item below. Put `unknown`, `not found`, `not applicable`, or `not tried` instead of silently omitting a rule. Every known number has a source; every simulator-only result is labelled as such.

### Player-facing rules

1. Controls: attack buttons, guard, movement, jumps, crouch, dash/run, hop, evade, sidestep, air actions, command notation, simultaneous buttons, and input leniency.
2. Health and damage: health, damage formulas, combo scaling, counter hits, stun, guard damage, recoverable health, minimum damage, and round reset.
3. Guard and defence: high/mid/low rules, guard button or direction, just guard, parry, armour, crushes, guard gauge, guard breaks, and evasions.
4. Throws: range, startup, command, break inputs and windows, air/command throws, throw invulnerability, hit throws, and side/back differences.
5. Meters and forms: starting values, gain/loss, spending, caps, timed states, transformations, install modes, rage/heat/beast mechanics, and resource reset rules.
6. Movement and reactions: launch, juggle, wall splat, floor hits, knockdown, techs, wake-up options, air recovery, ledges, ring out, pushback, turn-around, and stage hazards.
7. Match rules: rounds, timer, win conditions, team rules, stage boundaries, rematches, and training-mode differences.
8. Move data: frame-rate, startup/active/recovery counting, hit levels, hit/block advantage, hit reactions, cancels, chains/strings, stance transitions, special-cancel rules, and super/finisher rules.

### Implementation contract

For each rule, state:

- the original behavior and numbers;
- the source path or citation;
- the FightingEngine mechanic, setting, or code path that implements it;
- the exact character/stage files an author must fill in;
- whether it is built, partly built, simulator-tested, editor-tested, impossible, or unknown;
- one regression or editor test that demonstrates it.

Link reusable mechanics to `_shared/mechanics_catalogue.md`. Add a row to that catalogue when a mechanic can be reused by another game or character. Keep game-specific names and notation inside `games/<game>/`; shared contracts must remain game-neutral.

## Human and agent access

- Start at `games/<game>/game.md`; it links the extraction path and the mechanics contract.
- Use headings and tables with stable terms so an agent can search for `controls`, `guard`, `throws`, `damage`, `meters`, `movement`, `stage`, or `build mapping`.
- Keep source links beside the claims they support.
- Give commands that can be copied by hand, with the working directory and expected output.
- Keep an explicit open-points list at the end of each blueprint.
- Never turn a guess into a default. An unknown rule must block only the affected implementation and explain how to verify it.

## Review gate

A blueprint is ready for the Creator Toolbox when a new author can answer, without opening another game's files:

1. What controls and notation does this game use?
2. What mechanics must be configured for a faithful character?
3. Which source files and tools provide each required value?
4. What is already supported by FightingEngine, and what is not?
5. Which tests prove the implementation?
6. What remains unknown, and what evidence would close it?
