"""Exercise the run command with an isolated recipe and a fake step."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pipeline
from _shared.tools import ledger


class PipelineLedgerTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(folder)
        self.enterContext(patch.object(pipeline, "PIPE", folder))
        self.enterContext(redirect_stdout(io.StringIO()))
        (self.root / "input.txt").write_text("sample", encoding="utf-8")
        self.step = {"id": "fake", "title": "Fake step", "needs": ["input.txt"],
                     "makes": ["output.txt"], "run": [sys.executable, "-c",
                         "from pathlib import Path; Path('output.txt').write_text('ok')"]}
        self.enterContext(patch.object(pipeline, "load", return_value=([self.step], {"name": "demo"})))

    def attempt(self):
        return pipeline.main(["run", "demo", "fake"])

    def test_pass_and_nonzero_exit_are_recorded(self):
        self.assertEqual(self.attempt(), 0)
        self.step["run"] = [sys.executable, "-c", "raise SystemExit(7)"]
        self.assertEqual(self.attempt(), 7)
        passed, failed = ledger.read("demo", root=self.root)
        self.assertEqual(passed["result"], "pass")
        self.assertEqual(failed["result"], "fail")
        self.assertEqual(failed["step"], "fake")
        self.assertTrue(passed["time"])
        self.assertGreaterEqual(passed["duration"], 0)
        path = str(self.root / "input.txt")
        entries = [(path, hashlib.sha256(b"sample").hexdigest())]
        self.assertEqual(passed["inputs"], {path: hashlib.sha256(json.dumps(entries).encode()).hexdigest()})
        self.assertIn(str(self.root / "output.txt"), passed["outputs"])

    def test_missing_input_is_recorded_as_failure(self):
        (self.root / "input.txt").unlink()
        with self.assertRaises(SystemExit):
            self.attempt()
        self.assertEqual(ledger.read("demo", root=self.root)[0]["result"], "fail")
