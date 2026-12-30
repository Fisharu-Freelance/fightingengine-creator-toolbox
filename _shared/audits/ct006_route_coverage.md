# CT-006 route coverage

All 13 games in [the blueprint index](../../games/blueprints.json) have a route card and an extraction guide. The catalogue lists four verified routes, four partial routes and five unknown routes. Each unknown route has zero extraction steps.

| Unknown route | What blocks extraction |
| --- | --- |
| [Street Fighter III Third Strike](../../games/street_fighter_3_third_strike/route.json) | The setups need matching revisions. The repository lacks a CPS-3 fighter reader. |
| [Street Fighter IV](../../games/street_fighter_4/route.json) | The proposed Ultra Street Fighter IV rig and idle check remains untested. Recognizing an EMO file does not verify its companion files or skeleton. |
| [Tekken 3](../../games/tekken3/route.json) | Face decoding and texture identification remain unresolved. |
| [Tekken 7](../../games/tekken7/route.json) | The release and format need identification before matching Steve's clip and move on the same build. |
| [Virtua Fighter 5](../../games/virtua_fighter_5/route.json) | The release and source format are unidentified. |

Run `python pipeline.py route` from the repository root to compare the current catalogue with the index. Append a game ID to see its stop condition. An unknown route prints `BLOCKED` and exits with code 1.
