# Stages from generated or bought models
A stage is a list in `04_blender/tools/stage_designs.py`: arena, light, weather, models with size, triangles, prompt and places. `build_stage.py` turns it into a
playable stage at once, with simple bodies as stand-ins, and swaps each stand-in for your file as soon as it is there.

1. Build: `<FightingEngine python> 04_blender/tools/build_stage.py TempleCourt --pictures`. Result: `07_test/stages/TempleCourt/stage.json`, pictures in `07_test/stages/pictures`.
2. Get the models (Meshy or any other source). Sizes and prompts: `stage_brief.py` writes them as a page, `07_test/stages/brief/index.html`.
3. Save them as `07_test/stages/assets/<stage>/<name>.glb`, pictures as `<name>.png`. The names must match.
4. `build_stage.py TempleCourt --check` lists what is missing, too heavy or turned the wrong way. Then build again as in step 1.
5. Editor: Stage > Open Stage > the `stage.json`.

Your own stage: copy a block in `stage_designs.py`, change it, build. All five finished blocks are examples.

| Thing | Value |
| --- | --- |
| Units | metres; a fighter is about 1.8; floor at 0; x = left/right, y = away from the camera, z = up |
| Model file | GLB, one object, front towards the viewer, flat bottom; scale and origin don't matter, the builder sets both |
| Triangles | see the design; over 1.5 times as many are thinned out |
| Pictures on models | up to 2048; base colour, roughness, metallic, normal |
| See-through | only from pictures (`fence.png`, `moon.png`), hard edges |
| Floor / sky | seamless square, one tile = 4 m / 2:1 panorama, horizon a quarter up |
| Limits of a stage | 4 directional and 8 point lights, 64 particle emitters |

By hand without this tool: build the scene in Blender with the guides `ring`, `spawn_1`, `spawn_2`, import it in the editor, set light and fog there (engine manual, page 21).

Checked with the engine's stage checker, its photo tool and fights in the simulator (outer walls; breaking wall and drop in the four stages that have them).
Not seen in motion yet: rain, snow, petals, moving ground, flickering sign.
