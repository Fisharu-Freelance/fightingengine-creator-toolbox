"""Keep game-named files out of the numbered stages; a game's own code belongs in games/<game>/.

Reads tracked files only, so the private roster does not change the result.
ALLOWED may shrink but not grow: when a file moves out, remove its row.
"""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
STARTS = ("tk8", "tekken", "kofmi", "vf4", "wavu")            # a name part that begins like this
WHOLE = {"kof", "bre", "pj", "ex2", "fm", "paul"}             # a whole name part
SHARED = "shared Tekken rules, until they become mechanics"
ALLOWED = {
    "05_generate/tools/rebuild_paul.py": "the only Tekken 8 build script, needed for version 1",
    "05_generate/tools/tekken_back_turned.py": SHARED,
    "05_generate/tools/tekken_tornado.py": SHARED,
    "05_generate/tools/tekken_damage.py": SHARED,
    "05_generate/tools/tekken_defence.py": SHARED,
    "05_generate/tools/tekken_floor.py": SHARED,
    "05_generate/tools/tekken_heat.py": SHARED,
    "05_generate/tools/tekken_input.py": SHARED,
    "05_generate/tools/tekken_launch.py": SHARED,
    "05_generate/tools/tekken_recovery.py": SHARED,
    "05_generate/tools/tekken_run.py": SHARED,
    "05_generate/tools/tekken_sounds.py": SHARED,
    "05_generate/tools/tekken_tackle.py": SHARED,
    "05_generate/tools/tekken_tailspin.py": SHARED,
    "05_generate/tools/tekken_wall.py": SHARED,
}


def stage_files():
    """Tracked files in the numbered folders. A bare `01_` would match nothing: git needs the star."""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", "0[0-7]_*"], cwd=ROOT, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [name for name in out.decode("utf-8").split("\0") if name]


def game_named(path, games):
    stem = Path(path).stem.lower()
    parts = re.split(r"[^a-z0-9]+", stem)
    return (any(part.startswith(STARTS) or part in WHOLE for part in parts)
            or any("_%s_" % game in "_%s_" % "_".join(parts) for game in games))


class StagePurityTests(unittest.TestCase):
    def setUp(self):
        self.files = stage_files()
        if not self.files:
            self.skipTest("needs a Git checkout")
        self.games = {p.name for p in (ROOT / "games").iterdir() if p.is_dir() and p.name != "_template"}

    def test_every_stage_is_read(self):
        self.assertEqual({"%02d" % n for n in range(8)}, {name[:2] for name in self.files})

    def test_no_new_game_named_files(self):
        found = {name for name in self.files if game_named(name, self.games)}
        self.assertEqual(set(), found - set(ALLOWED), "move these to games/<game>/")
        self.assertEqual(set(), set(ALLOWED) - found, "these are gone: remove their rows from ALLOWED")

    def test_names_that_must_be_caught(self):
        for name in ("02_normalize/tools/tk8anim.py", "03_spec/tools/wavu_compare.py", "01_extract/bre_system.py",
                     "04_blender/tools/street_fighter_4_rig.py"):
            self.assertTrue(game_named(name, self.games), name)
        for name in ("02_normalize/tools/bake_textures.py", "04_blender/tools/build_model.py", "01_extract/breakdown.py"):
            self.assertFalse(game_named(name, self.games), name)


if __name__ == "__main__":
    unittest.main()
