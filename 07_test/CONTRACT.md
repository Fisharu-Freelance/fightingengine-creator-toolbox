# Stage 7: Test
One job: find out what works, first in the simulator, then by hand.

**Inputs:** the built project, `characters/<name>/edit_list.md`.

**Process**
0. Once per PC: `pipeline system --measure`. It says how many engines fit, which tests to run when, and how long they take.
1. `tools/simulate.py` plays one case in the real engine without a screen. It shows states, hits, positions and health, not looks, sound or feel.
2. `tools/regression.py` before and after every batch. Review every changed line; `--accept` (stores that run) only when all are intended. Run nothing else in the engine meanwhile. `07_test/test_engine.txt` (set by `pipeline system --apply`) names a folder on a fast drive: the tests run from a copy there that updates itself.
   From the repository root, `python 07_test/tools/find_combo.py characters/<name>/combos.json` finds the timing of combos from a guide and names the step that drops. It saves `combos_found.json` beside the input. Regression loads successful timings automatically for Paul only. For other fighters, add the successful inputs to `characters/<name>/tests.txt` as `case name = inputs`.
3. For the focused throw checks, run `python 07_test/tools/q1.py` before hand play. The user, in the editor, runs Test > Validation, Test > Move Links, the moves by hand, both sides, getting up, round start and end, and sounds.
4. Compare start-up and advantage with the spec. Mismatches go in the edit list.
5. Last: File > Export Match Pack, Play Match Pack.

**Outputs:** shared `07_test/baseline.txt` after acceptance, rows in the edit list.

**Check:** the regression shows no unexpected change, and the user has confirmed the items by hand.
