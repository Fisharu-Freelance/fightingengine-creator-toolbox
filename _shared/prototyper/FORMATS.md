# Files of the prototyper
The contract between the tasks. If a task and this page disagree, this page wins. JSON is UTF-8. Frames count from 1, both ends included, 60 per second.
Unknown value = `null`. Never invent one.

## source.json: where the moves of one fighter come from
| Key | Meaning |
|---|---|
| `character`, `game` | small letters, digits, `_` |
| `health` | health in the original game, or null |
| `spec` | path to the spec, relative to the folder the command is started in |
| `source`, `licence`, `publish` | copied into every clip |
| `sections` | section name in the spec -> `{"position": "stand", "crouch" or "air", "kind": "normal", "special", "super" or "other"}` |

## spec: read only
`{"states": {key: state}}`. Used from a state: `label`, `section`, `frames`, `hits`, `damage`, `level`, `reaction`, `wavu.input`. `wavu` may be missing.
`hits` = `[{"active": [first, last], "segments": [{"bone": "L_Hand"}, ...]}]`, empty if the state is no attack. Other keys: ignore.

## clips.json: the index
`{"format": 1, "clips": [clip, ...]}`, sorted by `hit_frame`, then `id`. Every clip has all these keys:
| Key | Rule |
|---|---|
| `id` | `<character>/<key of the state>` |
| `character`, `game`, `source`, `licence`, `publish` | from source.json |
| `name`, `section`, `frames`, `level`, `reaction`, `damage` | from the state (`name` = `label`); missing = null |
| `input` | `wavu.input`, or null |
| `hit_frame` | first active frame of the first hit |
| `hit_end` | last active frame of the last hit |
| `damage_percent` | `damage` / `health` x 100, rounded to 1 decimal; null if either is null |
| `limb` | bone of the first segment of the first hit, without `L_` or `R_`: Hand, LowerArm, UpperArm = `arm`; Foot, LowerLeg, UpperLeg = `leg`; all others = `body` |
| `position` | from `sections`; a section that is not listed = `stand` |
| `kind` | `throw` if `level` is `throw`; otherwise from `sections`; a section that is not listed = `other` |
| `launches` | true if `reaction` is `launch` or `upper_launch` |
| `follow_up` | true if the name ends in `(n/m)` with n of 2 or more |
| `picture` | `pictures/<id>.webp`, always; the file may be missing |

States without hits are left out.

## slots.json: the 19 slots (given, do not change)
Each slot: `id`, `label`, `trial` (true for the six of the first trial), `target_frame`, `prefer_damage` (`low` or `high`), `must`, `warn`.
`must` = conditions a clip has to meet: key of the clip -> list of allowed values.
`warn` = limits: `hit_frame_min`, `damage_percent_max`; either may be missing.
`style_shift` = frames added to `target_frame` per play style.

## Suggestions (what `suggest()` returns)
`{slot id: [clip id, ...]}` for every slot, 0 to 3 ids. The first is the suggestion, the others are the alternatives. Rules: task 2.

## prototype.json: what the page saves
```json
{"format": 1, "name": "jessica", "style": "rushdown", "weight": "normal",
 "picks": {"stand_lp": {"clip": "paul/Pl_lp00F", "suggested": true, "tune": {"hit_frame": 9}}, "super": null}}
```
| Key | Rule |
|---|---|
| `name` | starts with a small letter, then small letters, digits, `_`; 40 characters at most |
| `style` | `rushdown`, `grappler`, `long_range`, `all_round` |
| `weight` | `light`, `normal`, `heavy` |
| `picks` | slot id -> pick, or null for "nothing"; slots may be missing |
| `clip` | an id from clips.json |
| `suggested` | true if it is the clip the program had marked |
| `tune` | only changed values, may be `{}`: `hit_frame` (whole number, 1 to 120), `damage_percent` (0 to 100), `reach` (0.5 to 1.5, 1 = as in the clip), `on_block` (whole number, -40 to 20) |
