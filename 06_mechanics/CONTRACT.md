# Stage 6: Mechanics
One job: the game's own systems, one at a time, each with its test.

**Inputs:** `games/<game>/system_mechanics.md` (the rules and where they come from), the character's mechanics file.

**Process**
1. Read the rule in a source and write it down with its numbers. 2. Look for the engine's setting: `05_generate/references/engine_facts.md`, the engine manual, `combat-fields.json`, FightMan's files.
   3. Try it on a scratch copy of the project in the simulator. 4. Build it into the tools, with the numbers in the mechanics file. 5. Add a regression case.
2. The training opponent has to follow the same rules, or tests mislead.

Common ones: meters, damage scaling, combo limits, guard rules, counter hits, armour, parries, throws and breaks, wall and floor, getting up.
Power bars: at most 16, at most 64 images each, 262,144 pixels in all.

**Outputs:** `mechanics_<name>.json`, the game's rule tools in `05_generate/tools/`.

**Check:** each rule has a passing case in `07_test/tools/regression.py`.
