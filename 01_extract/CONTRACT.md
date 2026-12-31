# Stage 1: Extract
One job: get the character's files out of the game, unchanged.

**Inputs:** `characters/<name>/intake.md`, `games/<game>/game.md` (tools and export settings).

**Optional source check** from the project root

For the complete [manual planning flow](../_shared/by_hand.md#plan-an-import-without-ai),
run `python pipeline.py route`, then `python pipeline.py import <game> <source>`.
The planner includes diagnosis and blocks when no verified extraction route matches.
For diagnosis alone use the commands below.

```powershell
python pipeline.py diagnose "D:\My Games\Content"
python pipeline.py diagnose "D:\Disc images\Game (PS2).iso"
```

Leave the source in place. The check reads filenames and filesystem metadata recursively,
without opening archives, copying files, running extractors or uploading anything.
It reports likely formats and platforms, checks matching IoStore files and looks for
suggested tools on PATH. A portable tool outside PATH can still be used manually.
Names are clues only. An ISO alone cannot identify the console, and several formats
use the PAK extension. Verify the game version and runtime in the game's guide.
Exit 0 means the scan finished, even with missing tools. Invalid inputs exit 2.

## Game adapter interface

A game can implement an adapter in `games/<game>/adapter/`. The loader
selects it by game and can bind a fighter when extraction needs one. A
declarative adapter uses the game's existing `adapter.json` and route card.

| Call | Contract |
| --- | --- |
| `probe(source)` | Read-only diagnosis of source compatibility and prerequisites; a format hint is not release verification. |
| `inventory(source)` | Read-only summary of available files or fighters, when supported. |
| `extract(source, out)` | Run the trusted local extraction steps for the bound fighter, without writing into the source. |
| `normalize(out)` | Write the validated manifest and missing-items report for the exported folder. |

Each call returns a small JSON-serializable dictionary: `status` (`ok`,
`unsupported`, `blocked`, or `error`), `data` (a summary), `outputs` (paths),
`manual` (route guidance), and `problems` (structured diagnostics). For an
unsupported operation, give the route's reason in `manual`. Adapters do not
print game data, file contents, or captured tool output. The import planner
only diagnoses and plans; it never calls `extract` or `normalize`.

## Optional private evidence for the export step

Use only files you are authorized to inspect. Before writing anything, confirm that
you have permission for private local use. From the project root, adapt this example
to your own files and enter your own truthful statement.

~~~powershell
python 01_extract/provenance.py D:\Evidence\demo.json --input disc D:\Sources\demo.iso --statement "I created this demo and authorize local testing." --platform PC --release "Demo 1" --tool Reader 2.0 --output D:\Work\raw --confirm-local-use
~~~

Repeat --input LABEL FILE for each file, --tool NAME VERSION for each tool and
--output PATH for each output location. Use short unique labels without directories.
The helper reads files in blocks and records only labels and SHA-256 digests for
inputs. Outputs are recorded as supplied, without checking whether they exist.
Choose a new file outside the checkout and source folders. Keep it on private
local storage, outside sync folders, Git and shared evidence archives.

**By hand**, make the same local-use decision first. Run
~~~powershell
Get-FileHash -LiteralPath D:\Sources\demo.iso -Algorithm SHA256
~~~
for every input. In a private note record confirmation, your ownership or permission
statement, platform, title and release, each label with its hash, each tool with
its version and each local output path. Read versions from the tools' About screens.
Checkpoint hashes include paths and cannot substitute for individual file hashes.

Never enter credentials, keys, personal details or source contents in arguments or
notes. Arguments can remain in shell history. The helper rejects some common secret
patterns but cannot identify arbitrary secrets. Review all fields yourself.
This record grants no redistribution rights. The human authorization review and
per-asset license checks in _shared/qa4_creator_toolbox_import.md still apply.

**Process** (from the repository root)
1. The user exports the files with the tools named in `game.md`, into `01_extract/raw/<game>/<name>/`. Keep the folder structure of the export.
2. `python 01_extract/build_manifest.py 01_extract/raw/<game>/<name>` lists and sorts them (mesh, anim, texture, material, audio, data, ui).
   It knows the file types of Unreal exports best; add another game's types to `EXT_TYPES`.
3. Read `missing.md`.

Never write into the game's folder. Extraction may use user-supplied access or decryption material locally; do not store or commit that material.

**Outputs:** `01_extract/raw/<game>/<name>/` with `manifest.json` and `missing.md` (local only).

**Check:** body mesh, skeleton, animations, textures and sound are present, or `game.md` says where else they come from.
## Practice without game files
From the repository root, run `python -B -m unittest discover -s 07_test/unit -p test_glb_import.py -v`.
The `test_intake_to_spec` example writes intake notes, a three-joint rig, a motion and one CSV move
in a temporary folder. It checks two manifest runs, normalizes the motion and checks the resulting
61-frame move with the move-table reader. Python removes the folder afterward.

Expect missing animation, texture and audio warnings in the temporary report. The manifest counts
both GLBs as meshes and the CSV as other. The motion is inside a GLB, and the example omits
geometry, textures and sound. It stops before Blender or editor import.

## Optional checkpoints for stages 1 through 3

From the repository root, after the local export, run this example twice.
The second run verifies both reports and skips the command if everything matches.

```powershell
python 01_extract/checkpoint.py extract --input 01_extract/raw/demo/fighter --input 01_extract/build_manifest.py --output 01_extract/raw/demo/fighter/manifest.json --output 01_extract/raw/demo/fighter/missing.md -- python 01_extract/build_manifest.py 01_extract/raw/demo/fighter
```

Use only files you have permission to process and trusted local commands.
Keep exports, reports, checkpoints and access material private. Never write into
the installed game or put secrets in command arguments. The wrapper stores
aggregate SHA-256 fingerprints, counts, sizes and status, without file contents,
file names, command text or captured logs. Child commands still print normally.

- Choose extract, normalize or spec. Repeat --input for every dependency,
  including scripts, helper modules, configuration and upstream results.
  Repeat --output for every required result. A declared output inside an input
  tree is excluded from that input. Use separate source and destination files.
  Keep caches and unrelated files outside scanned trees. Use ordinary local
  files and folders without links.
- Run sequentially in contract order and stop on any failure. Use one writer
  and one command per stage per working directory. For multiple passes editing
  the same spec, wrap a driver that runs all passes and propagates errors.
  Each .checkpoints/<stage>.json holds only the latest attempt for that stage.
  Switching fighters in the same directory can cause extra runs.
- Resume by repeating the sequence from the beginning. Only a complete record
  matching command, inputs and outputs skips work. Use --force before the
  separator after environment or external data changes. A failed record gives
  the phase and, for a nonzero command, exit code. A running record may mean an
  interruption. Ensure the old process has stopped before retrying.
- Commands must safely regenerate their outputs and fail on incomplete work.
  Inspect and move aside partial results before retrying if necessary. The
  wrapper neither rolls back writes nor detects a successful command leaving
  stale files. Still review missing.md and each contract's checks.

**By hand** run the command after -- directly. Keep a private checklist of
the command version, input and output paths, sizes and SHA-256 values
(Get-FileHash for each file, including files in subfolders). Mark running
before starting, failed on errors and complete only after a zero exit,
unchanged inputs and verified outputs. Repeat in order, skipping only matching
complete entries. If unsure, regenerate from the last known good inputs.
