# Import a fighter with or without AI

**No AI** means you follow the game guide, run the tools and judge each result yourself. **Low AI** follows the same steps with optional help. If you start using an assistant during a no-AI test, record the run as assisted.

## Prepare a private workspace

Authorized private users may inspect, extract and decrypt their game files locally. Keep source game files, keys, credentials and extracted proprietary assets outside the checkout, out of Git and out of public submissions. Keep logs and screenshots private until you have checked them for sensitive details.

Create a local folder named `<Game Name>/References/` outside the checkout. For each useful move list, frame table or mechanics page, select the fighter and version, expand the relevant sections and use **Save as One Page**. Save the single HTML file there. Reopen it offline to check that the tables survived. Record the URL, game version and date beside it. Use game data first, saved references for gaps and an explicit “unknown” for anything still uncertain.

## Find the route

Open PowerShell in the toolbox folder and run `.\pipeline` to check your setup. Run `.\pipeline route` to list games and `.\pipeline route <game>` for one game's instructions. Replace angle brackets and their contents with the listed game ID. Read `games/<game>/game.md` and its extraction guide, usually `EXTRACT.md`.

Use `.\pipeline import <game> "<source>"` to plan with a local path. This checks source metadata. The [planner guide](by_hand.md#plan-an-import-without-ai) explains exit codes and how to run extraction separately.

**BLOCKED** means the toolbox cannot verify the next step with the current inputs. Read the reason before continuing.

- For a source mismatch, compare the release, platform, folder and required files with the guide. Correct the input and retry.
- For a missing tool, install or configure the named dependency and repeat the check.
- For missing or invalid route data or no verified extractor, save the message and stop that route. Report the game ID, version and redacted error to the maintainer. A listed game or a readable archive alone does not prove a fighter can be imported.

## Check each result yourself

1. **Choose one fighter.** For a new fighter run `.\pipeline new <name> <game>`. For an existing one resume with `.\pipeline status <name>`. Use `.\pipeline show <name> <step>` for instructions and `.\pipeline run <name> <step>` for command steps.
2. **Check extraction.** Follow the game's guide. Compare the output and any missing-file report with the expected model, textures, skeleton and clips. Keep the original source unchanged. Resolve missing required inputs before proceeding.
3. **Check the model and moves.** Follow [the manual steps](by_hand.md) through model, rig and import. Inspect scale, facing and bone assignments. Start with idle, walk, a jab and a launcher. Compare each clip, input and timing with its source. Label borrowed moves and unresolved values.
4. **Build and play.** Require zero lint errors. Open the project in the FightingEngine editor and test movement, attacks, guard and reactions. Record what you saw in `characters/<name>/edit_list.md`. A simulator pass covers only the simulator.

At each checkpoint, record what passed or what needs fixing. If something fails, correct the input or recipe, repeat that step and recheck dependent results. Resume with `status`. An `x` means done, `~` means an input is newer and `?` requires your judgment.

## Optional assistant

An assistant may explain a step, interpret a redacted error, compare reference notes, draft move rows or run documented local commands you authorize. Review its proposals against the sources. Keep private material local and give a remote assistant only sanitized information.

An assistant must not upload private files, disclose keys or credentials, invent missing data, silently substitute assets, mark a blocked route as passed or approve human checkpoints. You decide whether the fighter behaves correctly in the editor.
