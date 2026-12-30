# Bloody Roar Extreme: knowledge

Engine limitations and game-specific implementation findings. Gameplay rules belong in `system_mechanics.md`; source and extraction details belong in `game.md` and `EXTRACT.md`.

| Symptom or gap | Cause or current evidence | Fix or next evidence |
|---|---|---|
| Wall durability has conflicting values | `system_mechanics.md` contains a proposed `per_damage: 2` example and a provisional Alice simulator value of 5 times power and factors. Neither is a verified original segment strength. | Keep both values qualified. Resolve with stage data or controlled original-game crash measurements before setting a universal wall rule. |
| Hyper Burst coverage is conditional | The current builder distinguishes rival flags, flight/spin reactions and already-Hyper state; the documented same-game route does not prove every standing, grounded or mixed-opponent case. | Test standing hit-stun, flight, spin and grounded reactions against same-game and mixed opponents separately. Record unsupported combinations as unknown. |
| String timing fields need conversion review | Extracted tables use `press_until` and `next_starts`; the builder consumes `until` and `starts`, with conversion based on active-frame ends. | Keep raw and final columns distinct and verify one known string against source frame records before reuse. |
| Native throw-break boundary is not established | Shared engine checks exist, but the original game's exact ten-frame endpoint and wrong-first-press behavior are not documented. | Test just inside and outside the native window, wrong-then-correct input, and the shared engine rule independently. |
| Timer and round carryover sources are incomplete | The blueprint identifies broad guide/program references but not a specific timer locator or carryover passage. | Add exact source locators or mark the values unknown; do not infer original behavior from the simulator reset. |

Simulator results are not editor or live-game confirmation. Unknowns block only the affected implementation decision.
