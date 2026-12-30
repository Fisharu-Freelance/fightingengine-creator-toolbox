"""Offline integrity checks for the master Game Blueprint index."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAMES = ROOT / "games"


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate blueprint index key")
    return result


class BlueprintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads((GAMES / "blueprints.json").read_text(encoding="utf-8"),
                               object_pairs_hook=unique_keys)

    def test_contracts(self):
        self.assertEqual(set(self.index), {"version", "output_stages", "provenance_boundary", "games"})
        self.assertEqual(self.index["version"], 1)
        stages = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob("0[1-7]_*/CONTRACT.md"))
        self.assertEqual(len(stages), 7)
        self.assertEqual(self.index["output_stages"], stages)
        self.assertEqual(self.index["provenance_boundary"],
                         "_shared/game_blueprints.md#provenance-boundary")
        guide = (ROOT / "_shared/game_blueprints.md").read_text(encoding="utf-8")
        self.assertIn("## Provenance boundary", guide.splitlines())

    def test_coverage(self):
        folders = {p.name for p in GAMES.iterdir()
                   if p.is_dir() and not p.name.startswith(("_", "."))}
        self.assertEqual(set(self.index["games"]), folders)

    def test_route_coverage(self):
        for game, row in self.index["games"].items():
            with self.subTest(game=game):
                self.assertTrue((GAMES / game / "route.json").is_file())
                self.assertIn(row["extraction_route"], {"EXTRACT.md", "format.md", "game.md"})

    def test_references(self):
        fields = {"entry", "platform_release", "source_format", "extraction_route",
                  "controls_rules", "move_data_mapping", "tests", "unknowns"}
        for name, row in self.index["games"].items():
            with self.subTest(game=name):
                self.assertEqual(set(row), fields)
                guides = {p.name for p in (GAMES / name).iterdir()
                          if p.is_file() and p.suffix in {".md", ".json"}}
                self.assertIn(row["entry"], guides)
                for field, ref in row.items():
                    self.assertIn(ref, guides | {"unknown"}, field)
