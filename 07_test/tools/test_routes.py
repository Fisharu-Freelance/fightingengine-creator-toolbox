"""Offline CLI checks with synthetic sources and a disposable card catalogue."""
import json
from pathlib import Path
import shutil
import struct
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
        for game in ("tekken3", "tekken7", "virtua_fighter_5"):
            self.assertIn(f"{game} unknown", listing)
        self.assertNotIn("_template", " ".join(listing))
        self.assertIn("fm_extract.py", self.cli(0, "route", "fighter_maker"))

    def test_indexed_unknown_routes_explain_where_to_stop(self):
        games = ROOT / "games"
        index = json.loads((games / "blueprints.json").read_text(encoding="utf-8"))
        for game in index["games"]:
            with self.subTest(game=game):
                card = json.loads((games / game / "route.json").read_text(encoding="utf-8"))
                if card["status"] != "unknown":
                    continue
                self.assertEqual(card["steps"], [])
                self.assertTrue(card["stop"].strip())
                self.assertNotIn("TODO", card["stop"])
                plan = self.cli(1, "route", game)
                self.assertIn(f"Stop if: {card['stop']}", plan)
                self.assertIn("BLOCKED:", plan)

    def test_research_routes_stay_blocked(self):
        source = self.base / "sample.emo"
        source.write_bytes(b"synthetic")
        for game, scope, kind in (
                ("tekken3", "Disc and model layout", "unknown"),
                ("virtua_fighter_5", "Release and source format unknown", "unknown"),
                ("tekken7", "Steve", "unknown"),
                ("street_fighter_3_third_strike", "sfiii3nr1", "unknown"),
                ("street_fighter_4", "Ultra Street Fighter IV", ".emo")):
            with self.subTest(game=game):
                plan = self.cli(1, "route", game)
                card = json.loads((ROOT / "games" / game / "route.json").read_text(encoding="utf-8"))
                self.assertEqual(card["steps"], [])
                for detail in (f"{game} [unknown]", scope, f"Input: {kind}",
                               f"Guide: games/{game}/game.md", "BLOCKED"):
                    self.assertIn(detail, plan)
                result = self.cli(1, "import", game, source)
                reason = "source does not match" if kind == "unknown" else "no verified fighter"
                self.assertIn(f"BLOCKED: {reason}", result)

    def test_vf4_inventory_stops_at_opaque_files(self):
        # Minimal fields consumed by vf4_disc, with two sectors before the inner ISO.
        sector = 2048
        image = bytearray(43 * sector)

        def volume(base, entries):
            descriptor = (base + 16) * sector
            image[descriptor:descriptor + 7] = b"\x01CD001\x01"
            struct.pack_into("<I4xI", image, descriptor + 158, 18, sector)
            pos = (base + 18) * sector
            for name, start, size in entries:
                record = bytearray(33 + len(name) + (len(name) % 2 == 0))
                record[0] = len(record)
                struct.pack_into("<I4xI", record, 2, start, size)
                record[32] = len(name)
                record[33:33 + len(name)] = name
                image[pos:pos + len(record)] = record
                pos += len(record)

        body, motion = b"\x00opaque\xff", b"test"
        volume(0, [(b"VF4FILES.CVM;1", 20, 23 * sector)])
        volume(22, [(b"CH_TEST.MRG_GZ;1", 19, len(body)),
                    (b"MOTMRG_TEST.MRG;1", 20, len(motion))])
        image[41 * sector:41 * sector + len(body)] = body
        image[42 * sector:42 * sector + len(motion)] = motion
        source = self.base / "sample.iso"
        source.write_bytes(image)
        game = "virtua_fighter_4_evolution"
        plan = self.cli(1, "import", game, source)
        for detail in ("[partial]", "SLUS-20616", "5749", ".MRG_GZ", "BLOCKED"):
            self.assertIn(detail, plan)
        self.assertEqual(list(self.base.iterdir()), [source])

        reader = ROOT / "games" / game / "tools" / "vf4_disc.py"
        listing = self.cli(0, source, "mrg", script=reader)
        self.assertEqual([line.split() for line in listing.splitlines()], [
            ["8", "/VF4FILES.CVM:/CH_TEST.MRG_GZ"],
            ["4", "/VF4FILES.CVM:/MOTMRG_TEST.MRG"]])
        out = self.base / "copy"
        self.cli(0, source, "mrg_gz", "--to", out, script=reader)
        copied = out / "VF4FILES.CVM" / "CH_TEST.MRG_GZ"
        self.assertEqual([p for p in out.rglob("*") if p.is_file()], [copied])
        self.assertEqual(copied.read_bytes(), body)
        self.assertEqual(source.read_bytes(), image)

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
