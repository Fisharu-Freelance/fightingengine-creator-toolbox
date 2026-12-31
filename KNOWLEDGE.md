# FightingEngine knowledge: index

What holds for **any** source game. Open only the file you need.

| You need | File |
|---|---|
| Something looks or behaves wrong, or an error text | `07_test/references/symptoms.md`: search it, don't read it through |
| How an engine field, route, throw or gauge behaves | `05_generate/references/engine_facts.md` |
| To load a rebuilt project in the editor | `07_test/references/editor_loop.md` |
| What the linter checks | `05_generate/references/linter.md` |
| A picture of a move, menu or stage without the editor | `04_blender/references/pictures.md` |

What holds for one game only is in `games/<game>/knowledge.md`; one fighter's status is in `characters/<name>/`.
The examples come from the first character, Paul from Tekken 8, so file and state names in them are his.
Which tool is general and which belongs to a game: `_shared/code_map.md`.

Engine reference, look here before trying things out: the official manual, on this computer in `%LOCALAPPDATA%\Programs\FightingEngine\0.1.0\SDK\Documentation\en\guide` (13 controllers, 14 gauges and bars, 16 drawing and time, 20 stage falls), online https://fightingengine.com/docs/index.html (0.1.0; reactions, flight, gauges, events, attacks, combos, known issues each have a page), also
in FightingEngine's folder (local copy `Reference Material/FightingEngine_0.1.0_ref`); every valid field name is in `Runtime/engine/data/combat-fields.json`.

## Where new facts go
A symptom with its cause and fix: a row in `symptoms.md`. A fact about the engine: `engine_facts.md`. Only this index goes here.
