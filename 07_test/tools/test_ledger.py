"""Run ledger storage, using no engine or game data."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


class LedgerStorageTests(unittest.TestCase):
    def test_append_keeps_history_per_character(self):
        from _shared.tools import ledger

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first = {"step": "model", "result": "pass"}
            second = {"step": "model", "result": "fail"}
            self.assertEqual(ledger.read("demo", root=root), [])
            ledger.append("demo", first, root=root)
            ledger.append("demo", second, root=root)
            self.assertEqual(ledger.read("demo", root=root), [first, second])
            self.assertEqual(ledger.read("other", root=root), [])

    def test_character_cannot_escape_ledger_directory(self):
        from _shared.tools import ledger

        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                ledger.append("../demo", {}, root=Path(folder))
