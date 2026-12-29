"""Exports the QA match pack: every fighter and stage below in one folder, with the editor's own export and all its checks.

    <FightingEngine python> make_match_pack.py <new folder>

Reads the projects, never changes them. Open the result with File > Play Match Pack... > roster.json, on a computer with the same FightingEngine version.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

FE = Path(os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0"))
PIPE = Path(__file__).resolve().parents[2]
FIGHTERS = [("Paul", "Paul"), ("Alice", "Alice"), ("Terry", "Terry"), ("Donald", "Donald"), ("Zaki", "Zaki"), ("PoweredAkira", "Powered Akira"), ("TekkenDummy", "Tekken Dummy")]     # project, name shown; first two = first match
STAGES = [(PIPE / "07_test/stages/Dojo", "Dojo"), (PIPE / "07_test/stages/TestCage", "Test Cage"), *[(PIPE / "07_test/stages" / s, n) for s, n in (("SchoolRoof", "School Roof"), ("NeonAlley", "Neon Alley"), ("FreightTrain", "Freight Train"), ("TempleCourt", "Temple Court"), ("MoonFlowers", "Moon Flowers"))], (FE / "Stages/TrappedUnderIce", "Trapped Under Ice")]


def main(out):
    out = Path(out).resolve()
    if out.exists():
        raise SystemExit("%s exists already. Choose a new folder name." % out)
    sheets = [FE / "Projects" / p / "character.fedef" for p, _ in FIGHTERS]
    stages = [s / "stage.json" for s, _ in STAGES]
    gone = [str(p) for p in sheets + stages if not p.exists()]
    if gone:
        raise SystemExit("missing:\n  " + "\n  ".join(gone))
    engine = FE / "Runtime" / "engine"
    sys.path[:0] = [str(engine / "editor" / "python"), str(engine / "tools"), str(engine)]
    from creator.document import CharacterDocument
    from creator.game_export import export_game
    from creator.practice_setup_data import read_practice_fighter
    t = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        fighter = read_practice_fighter(sheets[0])          # the same one-fighter list the editor makes for an opponent
        roster = Path(tmp) / "roster.json"
        roster.write_text(json.dumps({"fighters": [dict(fighter)], "stages": [], "match": {}}, default=str), encoding="utf-8")
        result = export_game(CharacterDocument(sheets[0]), roster=roster, body=Path(fighter["character"]).parent, destination=out,
                             editor=FE / "Runtime" / "bin" / "fightingengine_editor.exe", material_tool=None,
                             opponent=sheets[1], stage=stages[0], screenpack=None, extra_fighters=sheets[2:], extra_stages=stages[1:],
                             fighter_names=[n for _, n in FIGHTERS[2:]], stage_names=[n for _, n in STAGES[1:]], player_name=FIGHTERS[0][1],
                             cancelled=lambda: False, progress=lambda *a: print("%4d s" % (time.time() - t), *a, flush=True))
    sys.path.insert(0, str(PIPE / "05_generate" / "tools"))
    import select_frames
    select_frames.apply(str(out))
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print("made", out, "| %d MB" % (size / 1e6), "|", {k: v for k, v in result.items() if k in ("matches", "made_with", "selection")} if isinstance(result, dict) else result)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    main(sys.argv[1])
