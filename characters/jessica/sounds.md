# Jessica CT-009 motions and CT-010 sounds

[assets.json](assets.json) lists proposed local filenames under motion/ and
audio/. Motion values are UAL1 search hints from [the clip table](clip_table.md).
Null means no selected candidate. Audio values are briefs for an adult woman
performer and original effects. The [sound table](sound_table.md) lists 13
candidates with source and licence notes. None is assigned to a reviewed slot.
No slot has verified rights. The header-only [sources.csv](sources.csv) records
zero files. Neither file changes [CT-008](build.py).

## Intake by hand (plan steps 5 and 8)

1. Use a private folder outside the checkout and generated project, for example
   `$HOME/JessicaAssets`. Start a UTF-8 sources.csv there with the supplied header.
   Make motion/, audio/, raw/ and evidence/ below it. Keep media, agreements and
   personal information private. Ask the owner before adding clips. The proposed
   project license is undecided.
2. Pick one target, starting with motion/walk_forward.json. Check the original
   publisher's item page and included terms for the exact pack edition, file
   and action. Check Roll direction visually. For audio, search for each brief
   on a recording creator's own item page or arrange a new recording with a
   written dedication. Check each take separately. A catalog filter, free
   download, third-party inventory or pack title cannot settle rights.
3. Add one row per target, quoting CSV fields containing commas. Omitted rows
   and blank evidence mean unknown. Keep status pending during investigation.
   Use rejected for conflicting terms, game rips, unclear ownership or unsuitable
   material. Archive superseded records privately before replacing a row.
4. Save dated item and terms evidence locally. For CC0-1.0 verify the exact
   dedication and authority to make it. For public-domain document the basis,
   applicable jurisdictions and supporting evidence for every layer. Check
   modification, commercial use and standalone redistribution of source and
   edited files. Check performers' written consent for reuse, recording ownership
   and any underlying samples or scripts. Exclude background music and other
   uncleared material. Escalate doubts to the owner for rights review. General
   permission to use in a game alone fails this policy.
5. After rights review, retain the authorized original under raw/. Record both
   hashes with `(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()`
   using each actual file path. Normalize as below. Keep a terms or status
   note beside each target, e.g. motion/walk_forward.json.license.txt.
   Mark reviewed only after checking every field and comparing hashes. Reset
   to pending on source, evidence or output changes.

| CSV fields | Enter |
|---|---|
| target, status | Exact folder/filename with forward slash, then pending, rejected or reviewed |
| source, author | Original item URL or private session ID, credited creator and rights holder |
| original, source_sha256 | Raw relative path, edition and action or take/time range, then lowercase hash of raw file |
| license, evidence | CC0-1.0 or public-domain for reviewed rows, then local evidence folder containing terms, item record and any releases |
| reviewed_on, reviewer, rights | YYYY-MM-DD, reviewer, scope and grounds including consent references or reason inapplicable |
| changes, target_sha256 | Tools and versions, trims, retiming, rig mapping or audio processing (unchanged if none), then lowercase output hash |

From the repository root run `python -B characters/jessica/test_assets.py`
for the template. Append `"$HOME/JessicaAssets/sources.csv"` for a private ledger.
This checks structure only. Manually match each file to its evidence and hashes.
Missing, rejected, pending or mismatched files stay out of the build.

To check coverage for CT-009 and CT-010 independently, run these from the root.

```powershell
python -B characters/jessica/test_assets.py "$HOME/JessicaAssets/sources.csv" --require-reviewed motion
python -B characters/jessica/test_assets.py "$HOME/JessicaAssets/sources.csv" --require-reviewed audio
```

Use `--require-reviewed all` for both. The checker validates the whole ledger
first (exit 2 on invalid input). It then lists missing, pending and rejected
targets in the selected scope (exit 1 if any remain). Exit 0 means every
selected target has a structurally valid reviewed row. The checker reads no
media or evidence. Candidate tables alone never count as records.

For a repeatable STATIC check, run `python -B characters/jessica/test_provenance.py`.
The header-only template passes format validation but fails coverage for all
9 motion and 12 audio slots. A reviewed field containing only a placeholder
such as `N/A`, `pending` or `-` fails validation. Explain any inapplicable
consent requirement in the rights field. Record the LEGAL decision separately.

## CT-009 handoff

In Blender select the verified action, identify the source rest pose and map
bones to the intended rig. Bake at 60 fps, remove duplicate travel already
provided by states and inspect hands, feet, loop seams and facing from front
and side. Export one [stage 2 clip](../../_shared/spec_format.md#a-clip-json-for-add_clipspy)
per target with name equal to the filename stem, frames, fps and tracks.
Use local xyzw rotations and travelling positions in skeleton-space cm.
A converter and tested retarget map are still needed.

| Stem | Proposed binding |
|---|---|
| idle, walk_forward, walk_back | Inspect idle and movement_set_walk_forward / movement_set_walk_back in the installed sample. Preserve start and stop transitions. |
| run | j_run, 34-frame loop with existing travel |
| jump_start, jump_air, jump_land | j_takeoff (4 frames), j_hop and j_jump (40-frame states with physics), movement_set_jump_land |
| roll_forward, roll_back | Reserve for future directional states per rules.md (30/35 frames). CT-008 has no Jessica roll routes. |

First preview one walk in the editor. For a future builder change, register
retargeted poses and replace only the corresponding character.feanim state
blocks after state() has appended the CT-008 blocks and before G.lint. Preserve
commands, travel and gravity. Keep FightMan locally for missing bindings.
Leave absent rolls disabled. Never infer a backward clip from a forward one.

## CT-010 handoff

Trim silence, check for clipping and export each take as 16-bit PCM WAV.
Audition in the editor as a sound bank. For later automation use a clean
folder containing only reviewed WAVs since [voices.apply](../../05_generate/tools/voices.py)
imports every WAV there. Call before lint with out, conf, empty moves and
grabs lists, and the private root. Set conf.folder to audio if clean.
Use conf.states because CT-008 writes attacks under states/. Proposed entries
use stems and one-based frames, two frames before first activity.

| State | Timeline |
|---|---|
| light_punch | voice_light@3 swing_light@3 |
| heavy_punch | voice_heavy@6 swing_heavy@6 |
| harbor_light, harbor_heavy | voice_rush@11 and voice_rush@17 respectively |
| tidal_break | voice_super@6 |

Set hurt, heavy and ko to single-element lists containing voice_hurt,
voice_hurt_heavy and voice_ko respectively. Verify the installed win state
before assigning voice_win at frame 1. Reserve hit_light and hit_heavy for
confirmed contact only. Test whiff and guard separately. Until contact hooks
exist retain sample impacts. Skip the audio override on incomplete banks or
unverified bindings. The helper replaces state sound sections and changes
attack and pain rules, so compare existing cues first. Never ship sample data.

After implementation rebuild from source using [CT-008 checks](README.md), require
zero lint errors, run regression separately and review differences before
acceptance. Check run release, tap/hold, landing and sound timing in the editor.
CT-010 still needs 12 actual item records with first-party evidence. Count public
domain alternatives separately from the CC0 goal.
