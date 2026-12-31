# Tekken 7 fighter research

## Extraction status

**Blocked.** [Candidates](../CANDIDATES.md) puts Steve first. His
plan (`characters/steve/plan.md`, private roster) proposes trying the Tekken 8 readers
on one clip and one move. Compatibility is unknown. His
intake (`characters/steve/intake.md`, private roster) records no fighter code or source
files yet. The [route card](route.json) therefore accepts no input and
provides no extraction steps.

From the repository root, run `python pipeline.py route tekken7`.
Expect Steve, unknown input, this guide and `BLOCKED` (exit 1).
This checks the catalogue only.

## Reader check (planned, untested)

1. Record the platform, edition, patch, engine version and container format
   for one authorized copy. Identify Steve's internal code and the source
   records for one attack and its clip. Stop if the release, format or
   fighter identity remains uncertain. Keep files and exports private.
2. Record the reader version and check that the move references the same
   clip you preview on Steve's skeleton. Compare the pose sequence and
   travel with the attack in the same build. Record any missing joints,
   timing differences or unresolved references.
3. Compare the input, first active frame and damage on a normal hit against
   that build. Record the frame counting convention and any discrepancies
   in the intake. A mismatch or missing measurement leaves that field open.
   A match covers only this sample. The [two-move comparison](../CANDIDATES.md#advice)
   still needs a second attack.

## Open points

Platform, release, source formats, reader support and output paths remain
unknown. The [mechanics checklist](system_mechanics.md) still needs sources
for controls, guard, stance transitions, Rage and frame timing before build
mapping. Do not inherit Paul's settings from Tekken 8.
