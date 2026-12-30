# Bloody Roar: notation for every fighter's combos

From the user (28 December 2026) and the Mizuumi FAQ and glossary. Use it for all fighters of the series.

| Written | Means | In `simulate.py` |
|---|---|---|
| P K B G H | punch, kick, beast, guard/throw, hyper | 1, 3, 2, 4 for P, K, B, G (`sheet.buttons` in the recipe) |
| 1-9 | direction as on a number pad, facing right: 6 forward, 4 back, 2 down, 8 up, 5 neutral | `db d df b n f ub u uf` |
| 236, 214 | quarter circle forward, back | `d:3 df:3 f+..`, `d:3 db:3 b+..` |
| X, X | link or string: next input after the first one hit | `n:<frames>` between them |
| xx | cancel into a command move | short `n:` |
| (ac) | air cancel: up right after a hit on an airborne opponent. Beast and Hyper Beast only (Uranus also as human) | `u:3` after the hit |
| instant dash | un-jump: roll from 8 to 6 (or 4) right after an air cancel, which keeps the fighter on the ground | `u:2 uf:2 f:..` |
| j. | in the air | after `u:3` |
| (ch) | counter hit: hits the start of the opponent's attack | opponent attacks after `\|` |
| wr. | while rising from a crouch | after `d:20 n:2` |
| dl. / w. / [X] | delay / whiff / hold | |
| (gb) / (G) | guard break / G-cancel | |

If a guide's input and the game's own command list differ, the game's input counts (user, 28 December 2026).
