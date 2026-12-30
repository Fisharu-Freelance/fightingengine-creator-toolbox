# <Game>: sources, formats and tools

This file is the entry point of a Game Blueprint. Follow the completeness and review gate in [`_shared/game_blueprints.md`](../../_shared/game_blueprints.md); a character author or agent should be able to start here and reach every rule, source, tool, and test without guessing.

Copy this folder to `games/<game>/` and fill it in. Write "unknown" where you don't know, and how you found out what you do know.

## The game
- Title, platform, version, engine:
- Where it is installed:
- Frame rate, health, number of attack buttons, notation used here:
- 3D or 2D, one against one or teams:

## Where the data is
| What | File or folder | Format | Tool that reads it | State (works / partly / unknown) |
|---|---|---|---|---|
| Model, skeleton, weights | | | | |
| Animations | | | | |
| Hand and face poses | | | | |
| Textures, materials | | | | |
| Sound: voice, hits | | | | |
| Moves: frames, damage, hitboxes | | | | |
| Links between moves | | | | |
| Throws (both fighters) | | | | |

What is encrypted, and what the user has to do themselves (keep authorized access material local and out of the repository):

## Space and scale
- Units, up axis, forward axis, handedness:
- Root bone, bones that carry travel, helper bones that need merging:

## Frame data
- Source and its license:
- How its numbers count (does start-up include the first active frame?):

## Rules that differ from the engine
List them here in one line each; details go in `system_mechanics.md` once you build them.
