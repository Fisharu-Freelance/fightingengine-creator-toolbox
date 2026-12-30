# Character prototyper: small tasks for a cheap model
Written 29 December 2026. Splits the trial of `_shared/prototype_a_character.md` (item CT-001) into five small tasks for a cheap model and four for a stronger one.
This folder stands alone: invented sample data, no game files. A cheap model needs nothing outside it.

## Order
| # | Task | Makes | Who | Needs |
|---|---|---|---|---|
| 1 | [Clip index](tasks/1_clip_index.md) | `clip_index.py` | cheap | - |
| 2 | [Suggestions](tasks/2_suggest.md) | `suggest.py` | cheap | - |
| 3 | [Warnings](tasks/3_tune.md) | `tune.py` | cheap | - |
| 4 | [Server](tasks/4_server.md) | `picker_server.py` | cheap | 2, 3 |
| 5 | [Page](tasks/5_page.md) | `picker.html` | cheap, a person looks at it | 4 |
| 6-9 | [Stronger model](tasks/strong_model.md) | review, pictures, command, build | strong | see there |

Tasks 1, 2 and 3 can be done in any order. Files: [FORMATS.md](FORMATS.md) (the rules), `slots.json` (the 19 slots), `sample/` (invented moves),
`source_paul.json` (settings for the real run), `check.py` (the test).

## How to run one task
1. **Copy this folder** somewhere outside the project and start the cheap agent in the copy. There is no git here to undo a bad edit.
2. New session for every task. Give it this, with the right number and file:

   > Read FORMATS.md and tasks/1_clip_index.md. Do only that task. Create only the file it names; do not change any other file.
   > Use only the Python standard library. When done, run `python check.py 1` and fix your file until it prints PASS. Never edit check.py, slots.json or the sample folder. Show me the last output.

3. Run `python check.py <number>` yourself. A model saying "it passes" is not a result.
4. FAIL twice in a row on the same line: stop, and give the file and the output to a stronger model.
5. Copy only the new file back here.

If `python` is not found, use the one of FightingEngine: `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0\Runtime\python\python.exe`.

**Do not put in the copy:** `03_spec/`, `01_extract/`, `02_normalize/`, pictures of clips, or a `clips.json` made from a real fighter. A cloud model's provider receives what it reads.
