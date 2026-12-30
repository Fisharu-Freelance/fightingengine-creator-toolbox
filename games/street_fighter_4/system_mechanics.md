# Street Fighter IV: the game's rules, and how to build them

[Source guide](game.md) | [Reusable mechanics](../../_shared/mechanics_catalogue.md) | [Blueprint review gate](../../_shared/game_blueprints.md#review-gate)

**Proposed editor check (unrun).** For a multi-hit move from the source guide, record the edition, patch and fighter version. Attempt the same cancel at each hit separately and record which follow-up starts, if any. Compare each trial in the editor before applying a cancel flag to the whole move.

Fill this in before the first character is built. Goal: the original rules as closely as FightingEngine allows. Don't take over another game's rules.
Look in the game's own files first (menu and help texts, tables, scripts), then in guides. Example: `games/bloody_roar_extreme/system_mechanics.md`.

Give every rule its numbers and its source, and say what was only tried in the simulator. "Open" is a valid answer; a guess is not.

1. **Health, damage, stun:** full health, damage formula, combo scaling, counter hits, hit and block stun, health that comes back
2. **Guard:** button or direction, levels, chip damage, guard breaks, parries, dodges
3. **Throws:** range, start-up, escapes
4. **Meters and forms:** start value, gain, loss, what they pay for, transformations
5. **Movement, falling, stage:** steps, runs, jumps, air recovery, getting up, walls, ring out, rounds and clock
6. **How to build each in FightingEngine:** works, not tried, or not possible
7. **Order of work, and open points**
