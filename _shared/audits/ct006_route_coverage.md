# CT-006 route coverage

All 13 games in [the blueprint index](../../games/blueprints.json) have a route card and an extraction guide. The catalogue lists four verified routes, four partial routes and five unknown routes. Each unknown route has zero extraction steps.

| Unknown route | What blocks extraction |
| --- | --- |
| [Street Fighter III Third Strike](../../games/street_fighter_3_third_strike/route.json) | The setups need matching revisions. The repository lacks a CPS-3 fighter reader. |
| [Street Fighter IV](../../games/street_fighter_4/route.json) | The proposed Ultra Street Fighter IV rig and idle check remains untested. Recognizing an EMO file does not verify its companion files or skeleton. |
| [Tekken 3](../../games/tekken3/route.json) | Face decoding and texture identification remain unresolved. |
| [Tekken 7](../../games/tekken7/route.json) | The release and format need identification before matching Steve's clip and move on the same build. |
| [Virtua Fighter 5](../../games/virtua_fighter_5/route.json) | The release and source format are unidentified. |

## Static check at `d9fe723`

The indexed IDs matched the tracked game cards exactly, excluding the template.
Each `extraction_route` points to a tracked guide inside the game's folder.

| Guide | Verified | Partial | Unknown |
| --- | ---: | ---: | ---: |
| `EXTRACT.md` | 3 | 1 | 0 |
| `format.md` | 1 | 2 | 0 |
| `game.md` | 0 | 1 | 5 |

`python pipeline.py route` exited 0 and listed every ID and status in sorted order.
For all 13 games, `python pipeline.py route <game>` matched the card's platform,
scope, input, tools, expected outputs, stop condition and ordered steps, and printed
the indexed guide path. All 19 `@` references resolved to unique guide lines.
Verified plans exited 0. All nine partial and unknown plans printed `BLOCKED`
and exited 1. No extraction or editor validation was performed.

## Test coverage

- `python -B -m unittest discover -s 07_test/tools -p test_blueprints.py` passed all 4 tests, including folder coverage, card presence, guide names and reference existence.
- `python -B -m unittest discover -s 07_test/tools -p test_routes.py` passed all 7 tests, including catalogue checks, blocked unknown plans with explicit stops and empty steps, synthetic imports and malformed cards.

The full comparison of tracked paths, catalogue rows and individual plans was a
separate audit check. The suites sample verified and partial CLI output and do
not compare every printed plan with its card.
