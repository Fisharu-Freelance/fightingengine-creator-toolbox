# Tekken 8: generic move inputs

Source: [Generic movelist, revision 64277](https://wavu.wiki/w/index.php?oldid=64277). The wiki marks this list incomplete. These are inputs and move families, not a claim that all fighters can execute every row.

A generic move normally has the same properties across fighters who have it, apart from hitboxes. A fighter-specific move can replace the generic move on the same input **in the same state**; the generic version is not a second selectable move there. The override does not by itself remove other generic moves or options on the same buttons in another state. Conversely, sharing an input does not establish that the move is inherited. Check each state and any string follow-up separately. The source does not give a complete list of how every fighter's overrides resolve.

| Situation | Inputs and move families |
|---|---|
| Heat available | `2+3`: Heat Burst. |
| Standing | `1`: jab; `1,2`: jab string. |
| Down-forward | `df+1`, `df+2`, `df+4`: mid check, uppercut and kick. |
| Jump/landing | `uf+1`, `uf+2`: directional jump punches; `UF+1`, `UF+2`, `UF+3`, `UF+4`: held-direction jump attacks; `uf,n,1`, `uf,n,2`, `uf,n,3`, `uf,n,4`: release-direction attacks; `While landing 3`: landing attack. |
| Running | `WR.F`: shoulder; `WR.OTG.F`: grounded trample; `WR.4`: slide; `WR.1+2`: running strike. |
| Held full crouch | `hFC.1`, `hFC.2`: crouching punches; `hFC.3`, `hFC.4`: crouching kicks. |
| Rising | `ws4`: rising kick. |
| Techable knockdown | `(Techable recovery).F`: quick forward recovery. |
| Lying face up, feet toward | `FUFT.3`, `FUFT.4`: wake-up kicks; `FUFT.3+4`: spring kick; `FUFT.d+3`, also `FUFT.d+4`: toe kick; `FUFT.f,1+2`: cross chop. |
| Other grounded orientations | `FUFA.3`, `FUFA.4`, `FDFT.3`, `FDFT.4`, `FDFA.3`, `FDFA.4`: wake-up kicks by orientation. |
| Back turned | `BT.1`, `BT.3`, `BT.d+1`, `BT.d+3`, `BT.uf+1`, `BT.uf+2`, `BT.u+3`: standing, crouching and jumping attacks from back turn. |
| Other system actions | `R.df+1+2`: Rage Art; `1+2+3+4`: Ki Charge; `(back to wall).b,b,UB`: four character-dependent wall jumps (punch, sidekick, backflip and divekick). |
| Throws | `1+3`, `2+4`: front throws; left, right and back throws depend on relative position. |

## Page and Cargo coverage

Revision 64277 contains **56 move templates**. The live `Move` query with `id LIKE 'Generic-%'` returned **49 rows**, with **48 distinct IDs**. Eight page IDs do not start with that prefix: the grounded cross chop `FUFT.f,1+2`, plus the seven `BT` moves above. Their absence from the filtered query does not imply absence from Cargo as a whole. Cargo has one extra `Generic-2+3` occurrence with different total duration and notes. Keep both occurrences distinct in the local snapshot; their relationship to the page version is still to be checked. The frame-data table and API replies stay in the ignored local cache.

Also check crush-field differences for `FUFT.3+4`, `uf,n,4` and the four wall jumps. The numeric parts agree between the page templates and filtered Cargo results, but that is not enough to treat the fields as equivalent. Notes also differ; no differing record was promoted to a canonical stat line.
