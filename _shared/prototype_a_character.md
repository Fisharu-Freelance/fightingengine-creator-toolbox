# Prototype a character

## Current picker and static check

Run `python pipeline.py prototype <name>`, save under that name in the page, then run
`python pipeline.py prototype <name> check`. Both commands use `01_extract/raw/prototyper` when
it contains `clips.json`, otherwise `_shared/prototyper/sample`. The save is
`<data folder>/<name>/prototype.json`. Changing indexes also changes which save is checked.

The check requires at least one pick and validates the saved name, slot and clip references,
and tuning ranges. It prints selected moves in slot order with tuned values overlaid on
indexed hit frame and damage percentage. Unknown values remain null. Partial selections are
allowed. Run `python _shared/prototyper/test_check_picks.py` for isolated sample checks.

For selected clips, the check compares known source frames before applying tuning.
They must be positive whole numbers with `hit_frame <= hit_end <= frames`.
Indexed damage percentages must be finite numbers or null. Missing timing or unresolved
damage produces a note on stderr. A changed hit frame also produces a retiming note
when the original frame is known. Neither note invalidates the save. A tuned start
can exceed the original length because the motion still needs retiming.

## Remaining build and editor gate

There is no prototype build command yet. The picker still needs a conversion to a recipe,
move table and compatible local motions and skeleton. The sample index contains invented
references. A clip ID does not identify a compatible motion file or skeleton.
The index reduces hit segments to a limb category and records only the outer hit
frames. Recover the actual hit bone or boxes and individual active windows before
writing attacks. Map slots to target inputs separately from source inputs.
Once conversion exists, run `python 05_generate/tools/build_character.py characters/<name>/recipe.json --check`,
then build without `--check` using a dedicated test project name (the generator replaces its output).
Record the build and lint result separately.

In the FightingEngine editor, open `Projects/<sheet.project>`, verify the intended fighter loads
without missing resources, start a test fight and trigger each selected trial move with its
mapped input. Compare the motion and hit timing against the checked picks. Change one pick,
save, rebuild and reopen to verify the replacement. Record the project, revision, inputs,
expected and observed moves and any load errors. Static checks and simulator runs cannot
establish this result.

## Target workflow

A page where you put a new fighter together by looking, not by filling in tables. For every button you see
two or three clips, pick one, and the pipeline builds a rough fighter that you can play in the editor.
It answers "is this fighter fun?" before anybody spends time on a model, a voice or fine animation.

The idea comes from a move picker page the project owner found: clips per button, a suggestion already marked,
a bar that shows when the attack hits, and a button that copies the picks.

## How it works for the person

1. **Start:** name, a play style (rushdown, grappler, long range, all-round), light / normal / heavy.
2. **Pick:** one row per slot. A suggestion is already marked, so only what you dislike needs a click.
   - The clip plays in a loop against an opponent; slow motion on demand.
   - Under it: the frame it hits, damage, height (high / mid / low), how far it moves, and a bar with the hit.
   - "Every clip" lists the whole library, with filters for height and speed.
3. **Tune:** startup, damage, reach and advantage as sliders. The page warns when a value is out of line with the
   built fighters (a frame 8 launcher, a combo over the Fisharu Fairness limit).
4. **Build:** "Save my picks" writes `characters/<name>/prototype.json`; `pipeline prototype <name> build` makes the project.
5. **Play it, change a pick, build again.** The picks stay, so round two is one click and one command.

Slots of the first version: light and heavy punch and kick standing, crouching and in the air (12), launcher, sweep,
throw, three specials, one super. 19 in all.

## What it is made of

| Part | Exists | Missing |
|---|---|---|
| Clip library | motions of the built fighters (local only), FightMan's | an index: number, hit frame, height, reach, movement, source, licence |
| Clips in the page | - | small looping pictures of each clip, all on the same plain body |
| Page that saves to disk | `07_test/tools/checklist.py` does this for the checklists | the picker page itself |
| Suggestions | move data of the built fighters | a rule per slot and play style; plain rules, no AI needed |
| Rough fighter out of tables | the table rules `build_character.py` uses, `build_dummy.py --free` | building without any game's files = open item CT-008 |
| Checks | simulator, lint, fairness | - |

**Licences:** clips out of a game stay on the computer of the person who has the game. What the repo ships is FightMan's
moves by reference and clips whose licence allows it (item CT-009). The index names the source of every clip, and the page
shows which picks have to be replaced before a fighter can be published.

## Order

Split into small tasks for a cheap model, each with a test, and four for a stronger one: `prototyper/README.md`.

1. **Trial with Paul**, the baseline: index and pictures for six slots with three clips each from his own moves,
   the page, `prototype.json`. No build yet. Decides whether picking this way feels right.
2. **Build:** `prototype.json` to a playable project, FightMan's body. Needs CT-008.
3. **Jessica is the first real use:** her play style and slots from `characters/jessica/plan.md`.
4. Sliders and warnings, then the whole library, then a section in the guide.

## Decided

- 29 December 2026: a prototype may mix clips from any game its maker has. Prototypes are private: they are not
  uploaded or shared. A fighter meant for publishing gets its own or freely licensed clips before that.

## Open question for the owner

- Body in the pictures: FightMan for everybody, or the fighter's own model as soon as there is one?
