"""Synthetic checkpoint integration tests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import checkpoint


class Checkpoints(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        Path("raw").mkdir()
        self.source = Path("raw/private-name")
        self.source.write_text("private-data")
        self.output = Path("raw/report")
        self.state = Path(".checkpoints/extract.json")

    def invoke(self, code="Path('raw/report').write_text('ok')", force=False):
        args = ["extract", "--input", "raw", "--output", "raw/report"]
        if force:
            args.append("--force")
        script = "from pathlib import Path; open('runs','a').write('x'); " + code
        return checkpoint.main(args + ["--", sys.executable, "-c", script])

    def test_resume(self):
        self.assertEqual(self.invoke(), 0)
        first = self.state.read_text()
        for secret in ("private-name", "private-data", "raw/report", "write_text"):
            self.assertNotIn(secret, first)
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(Path("runs").read_text(), "x")
        self.output.write_text("no")
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(self.state.read_text(), first)
        self.output.unlink()
        self.assertEqual(self.invoke(), 0)
        self.source.write_text("private-edit")
        self.assertEqual(self.invoke(), 0)
        self.assertNotEqual(self.state.read_text(), first)
        self.assertEqual(self.invoke(force=True), 0)
        self.assertEqual(self.invoke("pass"), 0)
        self.assertEqual(Path("runs").read_text(), "xxxxxx")

    def test_failure_and_retry(self):
        code = "Path('raw/report').touch(); raise SystemExit(int(Path('fail').exists()))"
        Path("fail").touch()
        self.assertEqual(self.invoke(code), 1)
        failed = json.loads(self.state.read_text())
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["exit_code"], 1)
        Path("fail").unlink()
        self.assertEqual(self.invoke(code), 0)
        for data in ('{"status":"running"}', "{"):
            self.state.write_text(data)
            self.assertEqual(self.invoke(code), 0)
        self.assertEqual(Path("runs").read_text(), "xxxx")

    def test_missing_output_and_mutated_input(self):
        self.assertEqual(self.invoke("pass"), 1)
        self.assertEqual(json.loads(self.state.read_text())["phase"], "outputs")
        self.assertEqual(self.invoke("Path('raw/report').touch(); Path('raw/new').touch()"), 1)
        self.assertEqual(json.loads(self.state.read_text())["phase"], "input recheck")
