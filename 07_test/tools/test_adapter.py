"""The adapter interface in 01_extract/CONTRACT.md, without game data."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "01_extract" / "tools")]
from adapter import load_adapter

GAMES = sorted(p.parent.name for p in ROOT.glob("games/*/adapter.json"))
KEYS = {"status", "data", "outputs", "manual", "problems"}


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.folder / "source"
        self.source.mkdir()

    def check(self, result):
        self.assertEqual(KEYS, set(result))
        self.assertIn(result["status"], ("ok", "unsupported", "blocked", "error"))
        json.dumps(result)                                    # the contract: JSON-serializable
        return result["status"]

    def test_every_declared_game_answers_in_the_agreed_shape(self):
        self.assertIn("tekken8", GAMES)
        for game in GAMES:
            with self.subTest(game=game):
                adapter = load_adapter(game)
                self.assertEqual("ok", self.check(adapter.probe(self.source)))
                self.assertEqual("unsupported", self.check(adapter.inventory(self.source)))
                self.assertIn(self.check(adapter.extract(self.source, self.folder / "out")), ("unsupported", "error"))
        self.assertEqual([], list(self.source.iterdir()), "the source must stay untouched")

    def test_tekken8_extraction_is_manual(self):
        result = load_adapter("tekken8").extract(self.source, self.folder / "out")
        self.assertEqual("unsupported", result["status"])
        self.assertTrue(result["manual"])

    def test_normalize_writes_the_manifest(self):
        (self.source / "body.glb").write_bytes(b"mesh")
        result = load_adapter("tekken8").normalize(self.source)
        self.assertEqual("ok", self.check(result))
        self.assertEqual(["manifest.json", "missing.md"], [Path(p).name for p in result["outputs"]])
        self.assertTrue(all(Path(p).is_file() for p in result["outputs"]))

    def test_unknown_game_is_refused(self):
        for game in ("", "no_such_game"):
            with self.assertRaises(ValueError):
                load_adapter(game)


if __name__ == "__main__":
    unittest.main()
