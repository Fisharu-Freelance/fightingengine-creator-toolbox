# Character spec format

The spec is where games stop mattering: stages 1-3 may differ per game, but they end in this file, and the generator reads only this.
Written from the file in use (`03_spec/character_spec.json`) and `gen_fe.py`; there is no schema check yet. All frames count from 1 and include both ends,
at 60 fps. Leave a value you don't know as null and note it; never invent one.

## Top level
| Key | Meaning |
|---|---|
| `character` | Name with the game |
| `fps` | 60 |
| `buttons` | Button name -> bit value in the engine, e.g. `{"LP": 64}` |
| `keys`, `button_names` | Keyboard keys and the names of the engine's 16 buttons |
| `states` | One entry per move, stance or throw half, see below |
| `movement_lists` | Moves possible only from a movement state: state -> `{game_move, frames, commands}` |

## A state
| Key | Meaning | Needed |
|---|---|---|
| `state` | Engine name, lower case, own prefix (`p_...`) | yes |
| `label`, `section` | Name and group in the move list | yes |
| `clip`, `frames` | Clip name and length | yes |
| `next` | State afterwards, usually `idle` | yes |
| `commands` | Moves it can go into, see below (may be empty) | yes |
| `hits` | `[{"active": [first, last], "segments": [{"name", "bone", "end_bone", "radius"}]}]`; radius in metres (0.13 for a limb); empty for no attack | yes |
| `damage` | In the **game's** numbers; the generator scales it | attacks |
| `level` | `high`, `mid`, `low`, `throw`, `unblockable` | attacks |
| `reaction`, `counter_reaction`, `air_reaction`, `guard_reaction` | Names from the reaction table (23-reactions) | attacks |
| `ground` | Also hits a lying opponent | no |
| `homing`, `tornado`, `perfect`, `heat_engager` | Marks from the first game; `tornado` = the one combo extender per combo | no |
| `game_move`, `game_index`, `game_startup` | Where it comes from, for looking things up. `game_move` is needed by the generator | `game_move` |
| `wavu` | The wiki's row `{input, startup, level, damage, block, hit}`. Used for comments and names; the key is named after Tekken's wiki | no |

## A command
| Key | Meaning |
|---|---|
| `target` | State it leads to |
| `start`, `end` | Frames of this state in which the input counts |
| `execute` | Earliest frame at which the target starts. 1 cuts the move off at once |
| `input` | `{"window": n, "steps": [{"directions": [6], ...buttons}]}`; directions as on a number pad, facing right |
| `exact` | Don't widen the window |
| `game_req`, `game_execute`, `shared` | The game's own values, for Tekken's timing step |

## A clip (JSON for `add_clips.py`)
`{"name", "frames", "fps": 60, "tracks": {bone: {"q": [[x,y,z,w], ...], "p": [[x,y,z], ...]}}}`: rotation per frame, position only for bones that travel.
Positions are in centimetres in Tekken's skeleton space; another game's reader has to end in the space of its own exported skeleton file.
