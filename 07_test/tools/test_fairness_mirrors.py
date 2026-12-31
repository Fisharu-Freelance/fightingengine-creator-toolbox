"""CT-012 offline checks for recorded mirror results. No engine required."""
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class MirrorComboTests(unittest.TestCase):
    @unittest.skipUnless((ROOT / "characters" / "paul" / "fairness_combos.json").is_file(), "needs the private roster (overlay.py apply)")
    def test_recorded_routes(self):
        for fighter in ("paul", "donald", "zaki", "powered_akira"):
            with self.subTest(fighter=fighter):
                path = ROOT / "characters" / fighter / "fairness_combos.json"
                combos = json.loads(path.read_text(encoding="utf-8"))
                # Only a subset of routes has a recorded mirror replay.
                results = combos["mirror_check"]["results"]
                self.assertIsInstance(results, dict)
                self.assertTrue(results)
                for name, result in results.items():
                    with self.subTest(route=name):
                        matches = [group[name] for group in
                                   (combos["normal"], combos.get("hard", {}), combos["gauge"])
                                   if name in group]
                        self.assertEqual(len(matches), 1, "Expected one matching combo")
                        self.assertIsInstance(matches[0], list)
                        inputs, minimum = matches[0]
                        self.assertIsInstance(inputs, str)
                        self.assertTrue(inputs.strip())
                        self.assertIs(type(minimum), int)
                        self.assertGreater(minimum, 0)

                        # fairness_check counts extra hits and rejects only shortfalls.
                        self.assertIs(type(result["hits"]), int)
                        self.assertGreaterEqual(result["hits"], minimum)
                        damage = result["damage"]
                        self.assertIn(type(damage), (int, float))
                        self.assertTrue(math.isfinite(damage))
                        self.assertGreater(damage, 0)
                        self.assertEqual(damage, round(damage, 1))


if __name__ == "__main__":
    unittest.main()
