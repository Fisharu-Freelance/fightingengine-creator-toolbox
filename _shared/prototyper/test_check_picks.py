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

    def check(self, success=True, mode="check"):
        result = subprocess.run([sys.executable, "pipeline.py", "prototype", "jessica", mode],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 1, result)
        if mode == "handoff":
            self.assertNotIn("Static pick check passed", result.stdout)
            self.assertNotIn("{", result.stdout)
        self.stderr = result.stderr
        return result.stdout if success else result.stderr

    def rows(self):
        return [json.loads(line) for line in self.check().splitlines() if line.startswith("{")]

    def change_jab(self, **fields):
        path = self.sample / "clips.json"
        index = json.loads(path.read_bytes())
        jab = next(c for c in index["clips"] if c["id"] == "testa/Jab")
        jab.update(fields)
        path.write_text(json.dumps(index))

    def test_handoff_sample(self):
        before = {p: p.read_bytes() for p in self.sample.rglob("*") if p.is_file()}
        report = self.check(False, "handoff")
        self.assertEqual(report, self.check(False, "handoff"))
        self.assertEqual(before, {p: p.read_bytes() for p in self.sample.rglob("*") if p.is_file()})
        self.assertFalse((self.root / "characters").exists())
        self.assertIn("air_lp (testa/AirPA): unknown source input", report)
        self.assertIn("super (testa/Final): unknown damage_percent", report)
        self.assertIn("17 selected", report)

    def test_complete_index_timing_and_source_input_do_not_authorize_generation(self):
        self.saved["picks"] = {"stand_lp": self.saved["picks"]["stand_lp"]}
        self.path.write_text(json.dumps(self.saved))
        report = self.check(False, "handoff")
        self.assertNotIn("unknown", report)
        for gap in ("motion files", "skeleton", "bone or boxes", "active windows", "target input"):
            self.assertIn(gap, report)
        self.change_jab(hit_end=None, input=" ")
        report = self.check(False, "handoff")
        self.assertIn("unknown hit_end", report)
        self.assertIn("unknown source input", report)
        self.change_jab(hit_end=0)
        self.assertIn("positive integer", self.check(False, "handoff"))

    def test_source_errors_before_tuning(self):
        self.saved["picks"]["stand_lp"]["tune"] = {"hit_frame": 5, "damage_percent": 3}
        self.path.write_text(json.dumps(self.saved))
        for start, end, frames, damage, message in [
            (True, 8, 10, 3, "positive integer"),
            (1, 0, 10, 3, "positive integer"),
            (9, 8, 10, 3, "hit_frame <="),
            (9, None, 8, 3, "hit_frame <="),
            (8, 10, 9, 3, "hit_frame <="),
            (8, 8, 8, float("nan"), "finite number"),
            (8, 8, 8, False, "finite number"),
        ]:
            with self.subTest(start=start, end=end, frames=frames, damage=damage):
                self.change_jab(hit_frame=start, hit_end=end, frames=frames, damage_percent=damage)
                self.assertIn(message, self.check(False))
                self.assertIn("stand_lp (testa/Jab)", self.stderr)

    def test_unknowns_and_retiming(self):
        jab = self.saved["picks"]["stand_lp"]
        self.saved["picks"] = {"stand_lp": jab}
        self.path.write_text(json.dumps(self.saved))
        self.change_jab(hit_frame=None, hit_end=None, frames=None, damage_percent=None)
        row, = self.rows()
        self.assertIsNone(row["hit_frame"])
        self.assertIsNone(row["damage_percent"])
        self.assertIn("unknown hit_frame, hit_end, frames, damage_percent", self.stderr)
        jab["tune"] = {"hit_frame": 20, "damage_percent": 0}
        self.path.write_text(json.dumps(self.saved))
        self.change_jab(hit_frame=8, hit_end=8, frames=8)
        self.assertEqual(self.rows()[0]["hit_frame"], 20)
        self.assertIn("retiming required from frame 8 to 20", self.stderr)
        self.assertNotIn("unknown", self.stderr)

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
