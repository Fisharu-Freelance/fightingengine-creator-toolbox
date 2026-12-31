# QA4 fresh-asset Creator Toolbox acceptance

This is the fresh-source half of QA4. It tests whether a new user can take one legally owned source set, keep it local, and use the repository's documented tools to produce a reproducible FightingEngine project. It does not authorize redistribution of game files or extracted assets.

For a plain-language no-AI or low-AI workflow, start with [`_shared/ai_assisted_import.md`](ai_assisted_import.md). It explains saved reference pages, human checkpoints, blocked routes, and the optional role of an assistant.

## Source boundary

1. Choose one game with a repository extraction guide and a source the tester is authorized to inspect.
2. Record only the game, release/platform, ownership basis, tool versions, and local source path. Never copy the source, access material, extracted files, credentials, or proprietary assets into the repository.
3. Make an external evidence folder outside the checkout. Store manifests, logs, screenshots, and hashes there; redact usernames and private paths before sharing.
4. Begin with a new character folder or an existing documented sample only when the guide says so. Do not reuse a prior generated project.

## New-game onboarding

Start with the [no-AI planner](by_hand.md#plan-an-import-without-ai). For a blocked
Warpath-like example, use an empty temporary folder as a stand-in for a source.

```powershell
$demo = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python pipeline.py import warpath $demo.FullName
$LASTEXITCODE
```

Expect unknown source, BLOCKED and exit 1. No extractor is selected. Record the
release, platform, container and missing reader privately before contributing.

### Contribute a route

Register the game under `games` in [the blueprint index](../games/blueprints.json) using the [coverage guide](game_blueprints.md) and copy
`games/_template/route.json` into its folder. The folder supplies the game ID and
the index's `extraction_route` names the human guide. Keep detailed settings,
troubleshooting and evidence there. Use unique JSON keys and all template fields.

- Set `platform` to the diagnosis name where known and `scope` to release and tested sample.
  Use a lowercase file extension including the dot, `folder` or `unknown` for `input`.
- Give `tools`, `outputs` and `stop` as short strings covering runtime, expected paths
  and observable failure conditions. Keep private paths and access material out.
- List `steps` in manual PowerShell order. A string starting with `@` selects exactly
  one guide line by its literal prefix after the marker. Use this for existing commands.
  Other strings print verbatim. Use `$source` for the prompted path.
- Start `status` at `unknown`, use `partial` for isolated steps and reserve `verified`
  for a documented successful fighter extraction within the stated scope.
  A missing card is unknown. Route status covers extraction only.

Check `python pipeline.py route <game>` against the guide, test the planner with
synthetic inputs and run `python -B -m unittest discover -s 07_test/tools -p test_routes.py`.
Keep fresh-source evidence private and complete the following gates separately.

When the source game has not been scanned before, QA4 tests the game adapter before it tests the fighter. Complete these repository-side artifacts first:

1. Add `games/<game>/game.md` with the platform/release, source format, tools, output locations, controls, rules, local-only boundaries, and known unknowns.
2. Add `games/<game>/EXTRACT.md` or document the equivalent extraction route in `game.md`. Name the extractor, raw output, manifest step, missing-data behavior, and legal/provenance boundary. Any unverified command is `TODO` until it runs on the fresh source.
3. Record format/reader notes and compare the game against `_shared/game_blueprints.md`. Cover controls, health/damage, guard, throws, meters/forms, movement/reactions, match rules, move data, source/tool mapping, tests, and explicit unknowns.
4. Use one representative fighter as the first adapter test. Do not add a broad roster until the representative model, clips, move data, and first editor slice work.
5. Preserve the failed first attempt and its evidence. A passing helper or parser is not proof that the complete new-game route works.

The new-game gate passes only when a clean user can follow the game guide without undocumented assumptions, the raw manifest names available/missing source files, normalization and spec generation are reproducible, and the first generated character reaches editor validation.

## Acceptance flow

The manifest helper reports missing categories. Compare its inventory with the game guide and record each missing file separately. The manifest includes a local path, so keep it private.

| Gate | Repository reference | Action | Pass condition | Evidence class |
|---|---|---|---|---|
| Source intake | `games/<game>/game.md` or `EXTRACT.md` | Follow the named tools and output location using the fresh source | The guide is sufficient without opening another game's files; unsupported formats fail clearly | manual + local log |
| Raw manifest | `01_extract/CONTRACT.md` | Run `python 01_extract/build_manifest.py <raw-folder>` when the game guide names that command | `manifest.json` and `missing.md` in the separate raw export folder identify the raw contents; source folder is unchanged | command + local manifest |
| Normalization | `02_normalize/CONTRACT.md` | Run the game's normalizer from its guide | Model, skeleton, textures, audio, and first four clips are inspectable in local outputs | manual inspection |
| Spec | `03_spec/CONTRACT.md` | Run the game's spec builder and required post-processors | Every move has a source; unknown values are null/noted rather than invented; links resolve | static review |
| Build | `05_generate/CONTRACT.md` | Run the documented character steps through `build` | Build reports zero lint errors and writes the generated project outside the checkout at the configured location. Review local reports such as `borrowed.md` separately | build log |
| Editor | `07_test/CONTRACT.md` | Open the project; run validation and move-link checks; play the minimum move slice | Project loads and the minimum playable slice works by hand | editor/manual |
| Rebuild | Stage 5 output rule | Delete the generated project and rebuild from source/spec inputs | Second build is reproducible without stale generated files | two logs + inventory |
| Provenance | local source index and character `sources.md` | Complete the source/license record for every borrowed motion, sound, model, and image | Every included asset has an acceptable source or is marked local-only and excluded from sharing | legal/manual |
| Safety | repository submission check | Follow [runbook row 17](qa4_fresh_install_runbook.md#run-sheet) for the dry run and manual review. Never use `--send` | No prohibited file, credential, engine file, or private path is included | automated + review |

## Evidence labels

Use exactly one label per result: `STATIC`, `SIMULATOR`, `BUILD`, `EDITOR`, `CLEAN-MACHINE`, or `LEGAL`. A simulator result cannot close `EDITOR` or `CLEAN-MACHINE`. A local source manifest cannot close `LEGAL` until the tester records the authorization/provenance decision.

## Freshness test

After the first successful build:

1. Save the source/spec/provenance records outside the repository.
2. Delete the generated project and any local generated output that the guide says is disposable.
3. Close the editor.
4. Repeat the documented build from the clean checkout and retained authorized source.
5. Compare the two inventories and logs. Any difference must be explained in the evidence.

A failure is any hidden dependency, missing command, vague traceback, silent fallback to a different character/source, unrecorded borrowed asset, or generated project that cannot be opened in the editor.
