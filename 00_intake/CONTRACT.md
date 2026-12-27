# Stage 0: Intake
One job: decide what is brought over, and find out early whether it can work.

**Inputs:** the user's wishes and their own copy of the game. Templates: `characters/_template/`, `games/_template/`.

**Process**
1. Is the game already in `games/`? If not, copy `games/_template/` and fill in what is known.
2. Copy `characters/_template/` to `characters/<name>/`. Fill in `intake.md`: look, files, what to leave out.
3. Answer the questions in `_shared/new_character.md`, section 2.

**Outputs:** `characters/<name>/intake.md`; for a new game `games/<game>/game.md`.

**Check:** the user agrees with the choices, and the first three questions of section 2 are a yes (or the plan says how to do without).
