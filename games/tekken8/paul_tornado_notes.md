## 3. Tornado (our bound): Tekken 8 is the baseline
Rule (user, 2026-12-28): behaviour, limits and wall rules come from Tekken 8. The bound of Tekken 6 and Tag 2 is not a model for Paul; when a fighter from one of those games is
imported, that game's own data goes into its own `games/<game>/` folder.

| Question | Tekken 8 | Ours |
|---|---|---|
| Per combo | one | one; only counted when it really happens, free again with the next combo |
| Walls | doesn't break them | same; next to a wall the splat comes first and the tornado stays available |
| Animation | the game's own clip | same clip (`tekken_bound.py`, style `tornado`) |
| Travel | carries far | 15% of it, so that a combo from round start doesn't reach the ring edge (user) |
