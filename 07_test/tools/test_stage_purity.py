"""Keep game-specific readers out of the numbered pipeline stages."""
from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGES = ("01_", "02_", "03_", "04_")
KNOWN_PREFIXES = {"tk8", "tekken", "kof", "kofmi", "bre", "pj", "ex2", "fm", "vf4", "wavu"}
PURITY_ALLOWLIST = {
    "05_generate/tools/rebuild_paul.py": "retained until the Tekken 8 public build split is decided",
}


def tracked_stage_files():
    output = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", *STAGES], text=True
    )
    return [Path(line) for line in output.splitlines() if line]


class StagePurityTests(unittest.TestCase):
    def test_no_game_named_files_in_stages(self):
        game_tokens = {
            path.name.lower() for path in (ROOT / "games").iterdir() if path.is_dir()
        }
        tokens = game_tokens | KNOWN_PREFIXES
        offenders = [
            str(path)
            for path in tracked_stage_files()
            if any(token in path.name.lower() for token in tokens)
        ]
        self.assertEqual(offenders, [], f"game-named stage files: {offenders}")

    def test_allowlist_is_explicit_and_outside_stage_gate(self):
        print("purity allowlist:")
        for path, reason in sorted(PURITY_ALLOWLIST.items()):
            print(f"  {path}: {reason}")
        self.assertTrue(all(not path.startswith(STAGES) for path in PURITY_ALLOWLIST))


if __name__ == "__main__":
    unittest.main()
