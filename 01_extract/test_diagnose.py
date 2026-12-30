"""Synthetic names only. No game, engine or extractor needed."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose


class SourceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def fixture(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return path

    def test_mixed_folder(self):
        for name in ("a/pakchunk0-Windows.PAK", "b/demo (PS2).ISO", "a/body.glb", "data.RAR"):
            self.fixture(name)
        with patch("shutil.which", side_effect=lambda tool: tool == "7z"), patch(
                "io.open", side_effect=AssertionError("opened a file")):
            lines = diagnose.diagnose(self.root)
            self.assertEqual(lines, diagnose.diagnose(self.root))
        self.assertEqual(lines[:2], [
            "Source: ISO disc image, RAR, exported assets, likely Unreal PAK",
            "Likely platform: PlayStation 2, Windows"])
        self.assertIn("Required tool: 7z found on PATH", lines)
        self.assertIn("Missing from PATH: FModel. Install", "\n".join(lines))

    def test_iso_runtime(self):
        disc = self.fixture("disc (Xbox).iso")
        with patch("importlib.util.find_spec", side_effect=[object(), None]):
            lines = diagnose.diagnose(disc)
        self.assertIn("Found in this Python: numpy", lines)
        self.assertIn("pip install Pillow", "\n".join(lines))

    def test_matching_pairs_are_local(self):
        index = self.fixture("a/demo.utoc")
        self.fixture("b/demo.ucas")
        self.assertIn("matching .ucas", "\n".join(diagnose.diagnose(self.root)))
        self.fixture("a/demo.ucas")
        self.assertNotIn("matching", "\n".join(diagnose.diagnose(index)))

    def test_ambiguous_names(self):
        self.assertEqual(diagnose.diagnose(self.root)[0], "Source: unknown")
        self.fixture("demo.iso")
        self.fixture("demo.pak")
        self.assertEqual(diagnose.diagnose(self.root)[:2],
                         ["Source: ISO disc image, PAK", "Likely platform: unknown"])

    def test_pipeline_from_external_directory(self):
        archive = self.fixture("empty archive.ZIP")
        pipeline = Path(__file__).resolve().parents[1] / "pipeline.py"
        for path, status in [(archive, 0), (self.root / "absent", 2)]:
            result = subprocess.run([sys.executable, pipeline, "diagnose", path],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, status, result.stderr)
            if status:
                self.assertIn("existing local folder", result.stderr)
            else:
                self.assertIn("Source: ZIP", result.stdout)
        self.assertEqual(list(self.root.iterdir()), [archive])
        self.assertEqual(archive.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
