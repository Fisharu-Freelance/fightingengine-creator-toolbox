# Stage 7 — Test
0. Before and after every batch of changes: `tools/regression.py` (compares with `baseline.txt`; `--save` once a change is right).
1. Editor: Test > Validation, Test > Move Links, Ctrl+S, F5 per move; swap sides and repeat.
2. Compare measured startup/active/recovery to the spec; log mismatches in `<character>_edit_list.md`.
3. Check walk loop, wake-ups (rise_center/prone/arc_l/arc_r), round motions, sounds.
4. File > Export Match Pack, Play Match Pack.
**Gate:** all checklist items pass on both sides.
