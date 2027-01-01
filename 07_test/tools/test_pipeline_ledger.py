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
        self.stdout = self.enterContext(redirect_stdout(io.StringIO()))
        (self.root / "input.txt").write_text("sample", encoding="utf-8")
        self.step = {"id": "fake", "title": "Fake step", "needs": ["input.txt"],
                     "makes": ["output.txt"], "run": [sys.executable, "-c",
                         "from pathlib import Path; Path('output.txt').write_text('ok')"]}
        self.enterContext(patch.object(pipeline, "load", return_value=(
            [self.step], {"name": "demo", "Name": "Demo"})))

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

    def status(self):
        self.stdout.seek(0)
        self.stdout.truncate()
        self.assertEqual(pipeline.main(["status", "demo"]), 0)
        return self.stdout.getvalue()

    def test_status_uses_hash_even_when_input_mtime_does_not_change(self):
        import os

        self.assertEqual(self.attempt(), 0)
        self.assertIn("[x] fake", self.status())
        source = self.root / "input.txt"
        old = source.stat()
        source.write_text("edited", encoding="utf-8")
        os.utime(source, ns=(old.st_atime_ns, old.st_mtime_ns))
        self.assertIn("[~] fake", self.status())

    def test_status_requires_every_declared_output_after_a_pass(self):
        self.assertEqual(self.attempt(), 0)
        (self.root / "output.txt").unlink()
        self.assertIn("[ ] fake", self.status())

    def test_zero_exit_with_missing_output_is_recorded_as_failure(self):
        self.step["run"] = [sys.executable, "-c", "pass"]
        self.assertEqual(self.attempt(), 1)
        record = ledger.read("demo", root=self.root)[0]
        self.assertEqual(record["result"], "fail")
        self.assertIn("output.txt", self.stdout.getvalue())

    def test_status_accepts_case_insensitive_character_names(self):
        self.assertEqual(self.attempt(), 0)
        self.assertEqual(pipeline.main(["status", "Alice"]), 0)
        self.assertIn("[x] fake", self.stdout.getvalue())

    def test_failed_run_is_not_done_even_when_outputs_exist(self):
        self.assertEqual(self.attempt(), 0)
        self.step["run"] = [sys.executable, "-c", "raise SystemExit(7)"]
        self.assertEqual(self.attempt(), 7)
        self.assertTrue((self.root / "output.txt").is_file())
        self.assertIn("[ ] fake", self.status())

    def test_status_preserves_file_fallback_without_history(self):
        self.assertIn("[ ] fake", self.status())
        (self.root / "output.txt").write_text("old build", encoding="utf-8")
        self.assertIn("[x] fake", self.status())

    def test_log_shows_newest_attempt_first(self):
        self.assertEqual(self.attempt(), 0)
        self.step["run"] = [sys.executable, "-c", "raise SystemExit(7)"]
        self.assertEqual(self.attempt(), 7)
        self.stdout.seek(0)
        self.stdout.truncate()
        self.assertEqual(pipeline.main(["log", "demo"]), 0)
        self.assertEqual([line.split()[3] for line in self.stdout.getvalue().splitlines()[1:]],
                         ["fail", "pass"])
