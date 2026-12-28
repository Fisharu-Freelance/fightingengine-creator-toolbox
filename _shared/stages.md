# Stages from generated or bought models
A stage is a list in `04_blender/tools/stage_designs.py`: arena, light, weather, models with size, triangles, prompt and places. `build_stage.py` turns it into a
playable stage at once, with simple bodies as stand-ins, and swaps each stand-in for your file as soon as it is there.

1. Build: `<FightingEngine python> 04_blender/tools/build_stage.py TempleCourt --pictures`. Result: `07_test/stages/TempleCourt/stage.json`, pictures in `07_test/stages/pictures`.
2. Get the models (Meshy or any other source). Sizes and prompts: `stage_brief.py` writes them as a page, `07_test/stages/brief/index.html`. `stage_brief_robot.py` writes one complete prompt per stage to paste (`07_test/stages/brief_robot/`), the most visible models first, so you can stop when the credits run out.
3. Save them as `07_test/stages/assets/<stage>/<name>.glb`, pictures as `<name>.png`. The names must match.
4. `build_stage.py TempleCourt --check` lists what is missing, too heavy or turned the wrong way. Then build again as in step 1.
5. Editor: Stage > Open Stage > the `stage.json`. Press Save as first if you want to change something: Test in Practice saves the stage too. If you forget, the next build
   keeps your version as `<stage>_edited_<n>`.
6. Animated onlookers (optional): `person(...)` in the design, file `<name>.glb` with skeleton, skin, a picture and one looping motion, in metres. Without the file nobody stands there.
7. In a match pack: more than one stage needs `grid.pick_stage` in the screenpack.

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

What the manual doesn't say (measured in a running match, 0.1.0):
- `particles`: speed is metres per frame; one emitter is one point without spread; each particle starts at a random angle, so no straight rain streaks. Solution: a picture with a
  cluster of drops, 64 scattered emitters. `burst` = frames it runs, `every` = period; with `burst` 1 nothing appeared.
- `uv_scroll` of a model part: tiles per second. `environment.fighter_light`: own light for the fighters, same form as `light`.
- `cast`: `"cast/cast.json"` = {"models": ["a.json"], "actors": [{model, position, yaw, clips: [{index, frames}], loop_start, offset}]}, all files side by side in `cast/`; the editor's
  importer turns an animated GLB into such a model and needs a picture on it. Up to 128 models, 256 actors.
- `render_stage.exe` shows onlookers at any `frame`, but no particles, no moving texture and no stage script. Those only show in a match.
- The manual says: leave the front open. Our stages have walls there too, because the camera goes round in a sidestep; `camera_occlusion` fades them.
- Also in the editor, not used by us yet: zones (fog, damaging floor), open edges with ring-out, background music and sounds.

Checked with the engine's stage checker, its photo tool, photos of real matches and fights in the simulator (outer walls; breaking wall and drop in the four stages that have them).
Seen in a match: rain, snow, petals, wind, moving ground, onlookers. Not seen yet: the flickering sign and the wall disappearing.
