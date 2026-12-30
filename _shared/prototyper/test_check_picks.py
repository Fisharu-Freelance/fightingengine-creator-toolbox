"""Exercise the public command in an isolated copy with no engine or local assets."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class PickCheck(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copy(HERE.parents[1] / "pipeline.py", self.root)
        picker = self.root / "_shared" / "prototyper"
        picker.mkdir(parents=True)
        for file in ("check_picks.py", "clip_index.py", "tune.py", "slots.json"):
            shutil.copy(HERE / file, picker)
        self.sample = picker / "sample"
        shutil.copytree(HERE / "sample", self.sample)
        self.path = self.sample / "jessica" / "prototype.json"
        self.saved = json.loads(self.path.read_bytes())

    def check(self, success=True):
        result = subprocess.run([sys.executable, "pipeline.py", "prototype", "jessica", "check"],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 1, result)
        return result.stdout if success else result.stderr

    def test_selection(self):
        picks = self.saved["picks"]
        picks["stand_lp"]["tune"] = {"hit_frame": 8, "damage_percent": 0, "reach": 1.2, "on_block": -2}
        self.saved["picks"] = {"stand_hp": picks["stand_hp"], "sweep": None, "stand_lp": picks["stand_lp"]}
        self.path.write_text(json.dumps(self.saved))
        before = self.path.read_bytes()
        output = self.check()
        self.assertEqual(output, self.check())
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual([json.loads(line) for line in output.splitlines() if line.startswith("{")], [
            dict(slot="stand_lp", clip="testa/Jab", hit_frame=8, damage_percent=0, reach=1.2, on_block=-2),
            dict(slot="stand_hp", clip="testa/Elbow", hit_frame=15, damage_percent=13),
        ])

    def test_local_index_never_falls_back_to_sample_save(self):
        local = self.root / "01_extract" / "raw" / "prototyper"
        local.mkdir(parents=True)
        shutil.copy(self.sample / "clips.json", local)
        self.assertIn("prototype.json", self.check(False))
        self.assertFalse((local / "jessica").exists())

    def test_invalid_selections(self):
        for change, message in [
            (dict(name="other"), "Saved name"),
            (dict(picks={"sweep": None}), "at least one"),
            (dict(picks={"stand_lp": dict(clip="missing", suggested=False, tune={})}), "known clip"),
        ]:
            with self.subTest(message):
                self.path.write_text(json.dumps({**self.saved, **change}))
                self.assertIn(message, self.check(False))


if __name__ == "__main__":
    unittest.main()
