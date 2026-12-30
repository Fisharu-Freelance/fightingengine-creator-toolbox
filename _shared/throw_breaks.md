# One throw break for everybody

Asked for by the user, 29 December 2026 ("We need a unified throw break system"). Replaces "every fighter breaks with the buttons of its own game" (28 December).
State: **built for all six fighters and the dummy.**

## The rule for the player
| You are caught by | Press | Time |
|---|---|---|
| a normal throw, also from the side or in the air | **D or F** (the two punch keys; one, not both) | 20 frames |
| a command throw (a motion or a special direction) | **D + F together** | 20 frames |
| a throw from behind, or a super that grabs | nothing helps | - |

- **The same keys for every fighter**, whatever the button is called: 1/2, P/B, LP/HP or X/Y. What counts is the place on the pad, not the name.
- **Shorter:** Paul's throws leave 14 frames if they caught you while you were attacking (counter hit). Never longer than until the damage lands: a fast throw must be broken before it hurts.
- **Break:** no damage, both step apart, nobody gets a free hit.
- Pressing both keys at once doesn't break a normal throw, or D + F would be the answer to everything. Kicks don't matter.
- **Reading it:** both hands or a motion = both keys. Everything else = any punch key. So the defender decides between two answers, not between the rules of six games.

## Why this way
- Tekken's 1, 2 and 1+2 is a guess between three that only Tekken players know. Two answers keep the guess and can be learnt in one round.
- Project Justice's 6 frames can't be reacted to and Terry's 10 to 16 depend on the button. 20 frames (a third of a second) is Tekken 8's own window.
- Donald's throw couldn't be broken, as in his original. With one rule for all it can. **To check with the user.**

## Per fighter
`1` and `2` are the engine buttons behind D and F.

| Fighter | Normal throws: `1 or 2` | Command throws: `1+2` | Never | Where | State |
|---|---|---|---|---|---|
| Paul, dummy | 1+3, 2+4, left side, right side | Chest Crusher, df+1+3, b+1+4, f,F+1+2, uf+1+2 | back, f+2 and f,f,F+2 hit grabs | `throw_breaks.buttons` in `06_mechanics/mechanics_paul.json` | built |
| Alice | f+G | qcf+G | back, Beast Drive | `games/bloody_roar_extreme/tools/bre_system.py`; delete `throw_break` in her recipe | built |
| Terry | f/b+HP, f/b+HK | - | - | `throws[].break` (frames) in his recipe | built |
| Zaki, Powered Akira | the throws, crouching and air throw | Houbu (Akira) | back, Denkou Tessa, Skull Slice | `break` 20, no `break_both`, in both recipes | built |
| Donald | throw, air throw | - | back | `break` 20 in his recipe (his throw hurts after 18, so 17) | built |
| a new fighter | everything without a motion | everything with a motion | back, supers | `break`, `break_both` in `throws` | the default |

## How it works
The victim plays a state lent by the thrower and takes no input, so the **thrower's** state reads the opponent's buttons and leaves with `partner_reaction` (`tekken_defence.py`,
`throws.py`). Both sides read the engine's buttons 1 and 2, so no fighter needs a setting of its own; `throw_break` in a recipe still exists for a fighter with other keys.

Air throws: both fall apart, the victim comes down within about 8 frames (measured, not seen by eye yet).

## Tests before it counts as done
For each fighter as thrower, against Paul: D, F, D+F, a kick, nothing; at frames 1, 19 and 21. Normal throw: D or F, not both. Command throw: only D+F. Then the reverse,
each fighter as victim of Paul's 1+3 and of a command throw. No break may cost health or leave a fighter stuck.
