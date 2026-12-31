# Game Blueprint Library shortlist

Candidates below are the games with repository-backed extraction routes marked `verified`. That status applies only to the exact release and fighter scope in the linked route card; it does not mean the Game Blueprint is complete. This list is a contributor starting point, not a ranking.

| Game and verified route scope | Existing evidence | Open work; Blueprint status |
|---|---|---|
| **Project Justice** — Dreamcast, European Track 3, Zaki (fighter 22) | [Route card](project_justice/route.json); [disc formats and extraction notes](project_justice/format.md); [mechanics notes](project_justice/system_mechanics.md). The route card specifies outputs: six colour GLBs, skeleton, clips, textures and `moves.json`. | Route stops if required colours or `own_1001` are missing; other fighters need manual part mapping. Mechanics still contain unknowns, including damage/scaling and special-move timing. **Blueprint: not done.** |
| **The King of Fighters: Maximum Impact** — PS2 USA, Terry | [Route card](kof_maximum_impact/route.json); [game/source guide](kof_maximum_impact/game.md); [system mechanics](kof_maximum_impact/system_mechanics.md). The route card specifies model, clip, move, voice and preview outputs. | Throw-break boundaries and several input, round and timing rules remain unverified; editor checks are unrun. **Blueprint: not done.** |
| **Bloody Roar Extreme** — Xbox Europe, Alice | [Route card](bloody_roar_extreme/route.json); [game/source guide](bloody_roar_extreme/game.md); [system mechanics](bloody_roar_extreme/system_mechanics.md). The route card specifies human/beast models and clips, sounds and move-table output. | Original wall durability and wear values are unknown; some mechanics are approximated or unsupported, and editor checks remain open. **Blueprint: not done.** |
| **Fighter Maker** — PlayStation USA, SLUS-00641, Skullomania | [Route card](fighter_maker/route.json); [game/source guide](fighter_maker/game.md); [system mechanics](fighter_maker/system_mechanics.md). The route card specifies Skullomania preview, GLBs, clips, moves and sounds. | The model reader handles only 7 of 42 body files; only Skullomania has been fully extracted. Guard, throws and several match rules remain unknown. **Blueprint: not done.** |

## Completion rule

None of these entries is marked `done`. A verified extraction route is not a completed Game Blueprint. Use the [Game Blueprint review gate](../_shared/game_blueprints.md#review-gate): document the player-facing rules, source and extraction path, FightingEngine mapping, supported and unsupported mechanics, tests, and remaining unknowns. Keep source and rights evidence scoped to the exact release; never add game files or extracted assets to this repository.

To contribute, choose one candidate above, read its linked guides and the [Blueprint contract](../_shared/game_blueprints.md), then report the concrete missing evidence or implementation mapping through [CONTRIBUTING.md](../CONTRIBUTING.md).
