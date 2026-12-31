"""Exercise the golden manifest CLI against small disposable projects."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("golden.py")


class GoldenTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        self.manifest = self.root.parent / "golden.json"

    def run_golden(self, command):
        return subprocess.run([sys.executable, str(SCRIPT), command, str(self.root), str(self.manifest)],
                              capture_output=True, text=True)

    def record(self):
        result = self.run_golden("record")
        self.assertEqual(0, result.returncode, result.stderr)

    def test_records_sorted_relative_paths_sizes_and_hashes(self):
        (self.root / "nested").mkdir()
        (self.root / "nested" / "item.bin").write_bytes(b"abc")
        (self.root / ".marker").write_bytes(b"")
        self.record()
        self.assertEqual([
            {"path": ".marker", "size": 0, "sha256": hashlib.sha256(b"").hexdigest()},
            {"path": "nested/item.bin", "size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()},
        ], json.loads(self.manifest.read_text(encoding="utf-8")))
        result = self.run_golden("compare")
        self.assertEqual(0, result.returncode, result.stderr)

    def test_reports_added_removed_and_same_size_changed_files(self):
        (self.root / "removed").touch()
        (self.root / "changed").write_bytes(b"abc")
        self.record()
        before = self.manifest.read_bytes()
        (self.root / "removed").unlink()
        (self.root / "changed").write_bytes(b"def")
        (self.root / "added").touch()
        result = self.run_golden("compare")
        self.assertEqual(1, result.returncode, result.stderr)
        self.assertEqual({"added: added", "removed: removed", "changed: changed"},
                         set(result.stdout.splitlines()))
        self.assertEqual(before, self.manifest.read_bytes())

    def test_missing_project_is_an_error_not_an_empty_snapshot(self):
        self.root.rmdir()
        result = self.run_golden("record")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("not a directory", result.stderr)
        self.assertFalse(self.manifest.exists())


if __name__ == "__main__":
    unittest.main()
