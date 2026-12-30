"""Offline CLI checks with synthetic sources and a disposable card catalogue."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class RouteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def cli(self, code, *args, script=ROOT / "pipeline.py"):
        result = subprocess.run([sys.executable, "-B", script, *args], cwd=self.base,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_catalogue(self):
        listing = self.cli(0, "route").splitlines()
        self.assertEqual(listing, sorted(listing))
        self.assertIn("fighter_maker verified", listing)
        self.assertIn("tekken7 unknown", listing)
        self.assertNotIn("_template", " ".join(listing))
        self.assertIn("fm_extract.py", self.cli(0, "route", "fighter_maker"))

    def test_research_routes_stay_blocked(self):
        source = self.base / "sample.emo"
        source.write_bytes(b"synthetic")
        for game, release, kind in (
                ("street_fighter_3_third_strike", "sfiii3nr1", "unknown"),
                ("street_fighter_4", "Ultra Street Fighter IV", ".emo")):
            with self.subTest(game=game):
                plan = self.cli(1, "route", game)
                for detail in (f"{game} [unknown]", release, f"Input: {kind}",
                               f"Guide: games/{game}/game.md", "BLOCKED"):
                    self.assertIn(detail, plan)
                result = self.cli(1, "import", game, source)
                reason = "source does not match" if kind == "unknown" else "no verified fighter"
                self.assertIn(f"BLOCKED: {reason}", result)

    def test_manual_only(self):
        source = self.base / "dummy (PS2) $test.ISO"
        source.write_bytes(b"synthetic")
        args = ("import", "kof_maximum_impact", source)
        output = self.cli(0, *args)
        self.assertEqual(output, self.cli(0, *args))
        for part in ("ISO disc image", "Required tools", "Expected outputs", "Stop if",
                     "EXTRACT.md", 'kofmi_extract.py" $iso $out te --pieces $rules'):
            self.assertIn(part, output)
        self.assertNotIn("$test", output)
        self.assertEqual(list(self.base.iterdir()), [source])
        self.assertEqual(source.read_bytes(), b"synthetic")

    def test_blocked(self):
        track = self.base / "Warpath (PS1).bin"
        track.touch()
        for game in ("warpath", "../fighter_maker", "tekken3", "street_fighter_ex2_plus",
                     "kof_maximum_impact", "project_justice"):
            with self.subTest(game=game):
                output = self.cli(1, "import", game, track)
                self.assertIn("PlayStation", output)
                self.assertIn("BLOCKED", output)
                self.assertNotIn("pj_extract.py", output)
        self.cli(2, "import", "warpath", self.base / "absent")
        self.assertIn("partial", self.cli(1, "import", "mugen", self.base))

    def test_bad_card_fails_closed(self):
        script = self.base / "01_extract" / "routes.py"
        script.parent.mkdir()
        for name in ("routes.py", "diagnose.py"):
            shutil.copyfile(ROOT / "01_extract" / name, script.parent / name)
        game = self.base / "games" / "demo"
        game.mkdir(parents=True)
        (game.parent / "blueprints.json").write_text(json.dumps(
            {"games": {"demo": {"extraction_route": "EXTRACT.md"}}}))
        (game / "EXTRACT.md").write_text("sample\nsample\n")
        card = dict(status="verified", platform="demo", scope="sample", input=".bin",
                    tools="python", outputs="report", stop="missing report", steps=["@sample"])
        for data in ("{", '{"steps":[],"steps":[]}', json.dumps(card),
                     json.dumps(dict(card, steps=[])), json.dumps(dict(card, status="ready"))):
            (game / "route.json").write_text(data)
            self.assertIn("invalid route", self.cli(1, "route", "demo", script=script))
