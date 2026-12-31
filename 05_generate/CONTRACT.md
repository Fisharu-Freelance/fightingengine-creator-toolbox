# Stage 5: Generate the FightingEngine project
One job: build the project from the spec. Never by hand.

**Inputs:** the spec, the clip list, the editor's import from stage 4, the mechanics file from stage 6. Reference: `05_generate/references/engine_facts.md`, `_shared/code_map.md`.

**Process**
1. `assemble_project.py`: FightMan's sheet with the new model. 2. `gen_fe.py`: moves, inputs, hitboxes, sounds. 3. The game's own rule tools. 4. Lint.
   One script per character runs all of it; Paul's is `rebuild_paul.py`.
2. After every rebuild reopen the project in the editor (`07_test/references/editor_loop.md`).

Rules of the file format: frames in `[Sound]`, `[Effect]`, `[Event]` and `[Projectile]` count from 0, most others from 1. Files use metres (the editor shows cm). Never
write a field twice in a section. Numbered sections start at 1 without gaps.

MUGEN files can't be pasted in: port one move at a time.

**Outputs:** `Projects\<Name>` in FightingEngine's folder. It is deleted and rebuilt each time.

**Check:** 0 lint errors; the editor's Test > Validation shows no issues.
