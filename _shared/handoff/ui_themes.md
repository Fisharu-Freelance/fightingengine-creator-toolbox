# Hand-off: themes for menus, title screen and fight bars

First read [ONBOARDING.md](ONBOARDING.md). The files under "Copy" are in the QA 2 package, folder `Claude work` (the training dummy in `Projects`, a match pack in `MatchPack`).

For a second computer or another account that knows nothing about this project. Written 28 December 2026.
**Goal:** an artist can turn their own pictures, fonts and sounds into a FightingEngine theme without programming, and one finished theme shows it.
The tool exists: `05_generate/tools/ui_theme.py` (`.\pipeline ui`). It makes, checks and builds themes; the engine's checker accepts them.

On GitHub: [this brief](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/handoff/ui_themes.md) · [what can be changed](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/_shared/ui_customisation.md) · [ui_theme.py](https://github.com/Fisharu-Freelance/fightingengine-character-pipeline-v1/blob/main/05_generate/tools/ui_theme.py)

## Set up the computer
Claude does it: [ONBOARDING.md](ONBOARDING.md), "set it up yourself". Branch: `ui-themes`.

## Copy to the second computer
| What | Size | Needed |
|---|---|---|
| `MatchPack` from the QA 2 package, stays where it is: `.\pipeline ui preview <theme> <that folder>` | part of the package | yes, for the pictures. Any other exported pack works too |
| Your logo, pictures, fonts and sounds | - | no, placeholders do |

Nothing else: the original theme is part of FightingEngine on every computer. No disc images, no Blender.

## Read
`_shared/ui_customisation.md` (what can be changed, what is still a guess, tests to do), the text at the top of `ui_theme.py`.

## Yours
`05_generate/tools/ui_theme.py`, `_shared/ui_customisation.md`, `ui/` (stays private, git ignores it). The hand-back note goes to `_shared/handoff/ui_HANDBACK.md`.

## Work, in this order
| # | Step | Done when |
|---|---|---|
| 1 | Look at own menus, cursors and bars in the game (logo, background and font on the title screen: seen working on 28 December 2026) | title, character select and a fight look right; logo and menu don't overlap |
| 2 | Add character select and a fight to `ui preview`. With the player's own `--ui-key confirm` the select screen stays empty (only the sky). What works: start the player with `--capture-after-frame 900`, wait until its log says `frames 120`, then send Enter to its window (`PostMessageW`, class name contains SOKOL) | bars, clock and names are visible in it. How the player photographs itself: `KNOWLEDGE.md`, "Pictures without the editor" |
| 3 | The five tests at the end of `ui_customisation.md` | each guess marked [?] is confirmed or corrected |
| 4 | Export a pack with a theme in the editor and play it | the theme shows on another computer too |
| 5 | Music, if test 4 finds the right key | heard on the title screen |
| 6 | One finished theme from the user's art | the user likes it |
| 7 | Someone who doesn't program follows the guide alone | write down where they get stuck, correct the guide |

Portraits: only collect the art (253 x 253 and 253 x 144 pixels, or larger with the same shape). The build step for them belongs to the main computer.
Leave the big ROUND / FIGHT / K.O. signs in `Runtime/round-calls` alone: they change the whole installed engine. Ask the user first.

## Copy back
The finished theme (`ui/<theme>` without `build/`) and the art for portraits.

## Rules
- The public repository never gets game files, FightingEngine files, `.blend` files or personal data. Copy those between your own computers.
- Read `AGENTS.md` first, then the files under "Read". Look things up in the engine's manual (`SDK/Documentation/en/guide` in the FightingEngine folder) before guessing.
- Copy the original game's logic; behavior matters more than exact animation. Every step must also be possible by hand.
- Never edit a built project by hand; change the source and build again.
- **Don't change:** `KNOWLEDGE.md`, `07_test/`, `05_generate/tools/` apart from the files named under "Yours", and other fighters' folders. Needed there? Write it into the hand-back note.

## Hand back
1. Commit small steps on the branch. Send finished pieces with `.\pipeline submit changes "<title>"` (first the list, with `--send` the pull request). Never push past that check.
2. Write `HANDBACK.md` in the folder named under "Yours": what is done, what was tested and how, what is open, what should change in the shared files, new symptoms and their fixes for `KNOWLEDGE.md`.
3. Copy back the private files listed under "Copy back".
On the main computer the branch is merged, everything is rebuilt and the full regression runs there.
