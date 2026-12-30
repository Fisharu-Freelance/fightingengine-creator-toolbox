# QA4 fresh-asset Creator Toolbox acceptance

This is the fresh-source half of QA4. It proves that a new user can take one legally owned source set, keep it local, and use the repository's documented tools to produce a reproducible FightingEngine project. It does not authorize redistribution of game files or extracted assets.

## Source boundary

1. Choose one game with a repository extraction guide and a source the tester is authorized to inspect.
2. Record only the game, release/platform, ownership basis, tool versions, and local source path. Never copy the source, access material, extracted files, credentials, or proprietary assets into the repository.
3. Make an external evidence folder outside the checkout. Store manifests, logs, screenshots, and hashes there; redact usernames and private paths before sharing.
4. Begin with a new character folder or an existing documented sample only when the guide says so. Do not reuse a prior generated project.

## Acceptance flow

| Gate | Repository reference | Action | Pass condition | Evidence class |
|---|---|---|---|---|
| Source intake | `games/<game>/game.md` or `EXTRACT.md` | Follow the named tools and output location using the fresh source | The guide is sufficient without opening another game's files; unsupported formats fail clearly | manual + local log |
| Raw manifest | `01_extract/CONTRACT.md` | Run `python 01_extract/build_manifest.py <raw-folder>` when the game guide names that command | Manifest and missing report identify the raw contents; source folder is unchanged | command + local manifest |
| Normalization | `02_normalize/CONTRACT.md` | Run the game's normalizer from its guide | Model, skeleton, textures, audio, and first four clips are inspectable in local outputs | manual inspection |
| Spec | `03_spec/CONTRACT.md` | Run the game's spec builder and required post-processors | Every move has a source; unknown values are null/noted rather than invented; links resolve | static review |
| Build | `05_generate/CONTRACT.md` | Run the documented character steps through `build` | Build reports zero lint errors and writes only to the configured FightingEngine project location | build log |
| Editor | `07_test/CONTRACT.md` | Open the project; run validation and move-link checks; play the minimum move slice | Project loads and the minimum playable slice works by hand | editor/manual |
| Rebuild | Stage 5 output rule | Delete the generated project and rebuild from source/spec inputs | Second build is reproducible without stale generated files | two logs + inventory |
| Provenance | local source index and character `sources.md` | Complete the source/license record for every borrowed motion, sound, model, and image | Every included asset has an acceptable source or is marked local-only and excluded from sharing | legal/manual |
| Safety | repository submission check | Run the dry-run submission check; do not use `--send` | No prohibited file, credential, engine file, or private path is included | automated + review |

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
