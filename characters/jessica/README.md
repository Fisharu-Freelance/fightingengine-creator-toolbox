# Jessica CT-008 | FightMan prototype

See [CT-009 motion and CT-010 audio intake](sounds.md) for local asset targets,
rights checks and planned bindings. CT-008 still uses the installed sample.

Step 2 of [the plan](plan.md). From the repository root with FightingEngine
and its Characters/FightMan sample installed, run the following in PowerShell.
The builder replaces only a marked Projects/Jessica. Keep edits in source.
No game exports, Blender model, Terry project or extraction step are needed
for Jessica. The separate comparison below needs installed Terry and TekkenDummy.

```powershell
python -B pipeline.py system --measure
python -m py_compile characters/jessica/build.py characters/jessica/test_j1.py
python -B characters/jessica/build.py
python -B -c "import sys,json; sys.path.insert(0,'characters/jessica'); from build import PROJECT; print(len([json.loads((PROJECT/p).read_text(encoding='utf-8')) for p in ('character.json','internal/rules/01-_info.ferules','internal/rules/14-gauges.ferules')]),'parsed')"
python -B characters/jessica/test_j1.py
git diff --check
```

Open Projects/Jessica in the editor. Try D and F (1 and 2), then down,
down-back, back + either punch for Harbor Rush. Tap straight up versus
holding past the four-frame takeoff. Tap forward, neutral, forward and hold
to run, release to stop. At one stock try down, down-forward, forward twice
with 2 on the last forward for Tidal Break.

CT-008 overlays FightMan. Its other commands, gauge and defenses remain.
The new power gauge starts at zero, caps at 300, adds 10 on hit and 5 on
Rush entry, and charges 100 on super entry. Exact meter display and gains
need editor review. First-hit bonus and victim gain are deferred.
Only vertical hop/jump use Jessica timing. The punches use sample fists and
sample reactions. Rush uses a moving punch as a shoulder placeholder.
Tidal Break is one advancing 22-damage hit. Travel, active length and recovery
are provisional. Three punches, final knockback, wall behavior, cancels,
custom guard, air resets and the rest of [the rules](rules.md) remain open.

## Simulator record, 30 December 2026

Lint reported 0 errors and 0 warnings. Both punches hit separately.
Both Rush strengths hit, were guarded standing and missed at range.
Tap/hold gave 29/35 airborne frames. Run lasted 16 frames and returned
to idle on release. In temporary copies 99 power gave heavy punch, 100
gave Tidal Break then heavy punch on a repeat. Editor play remains untested.

`python -B 07_test/tools/regression.py --only "terry "` failed during suite
construction because 07_test/stages/Dojo/stage.json is missing. This also
prevented the system measurement from counting all tests. The following
process-local substitution skips loading the unused hard Dojo variant.
The Terry filter selects no Dojo tests. Output was `24 24 match True`.
No baseline was accepted.

```powershell
python -B -c "import sys; sys.path.insert(0,'07_test/tools'); import regression as r; r.hard_dojo=lambda:None; a=sorted(r.report('terry ')); b=sorted(x for x in open('07_test/baseline.txt',encoding='utf-8').read().splitlines() if 'terry ' in x); print(len(a),len(b),'match',a==b); print(*set(a).symmetric_difference(b),sep='\n'); assert a and a==b"
```
