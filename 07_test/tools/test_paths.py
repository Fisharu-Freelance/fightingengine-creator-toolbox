"""Workspace path compatibility tests."""
import tempfile
import unittest
from pathlib import Path

from _shared.tools.paths import character_path


class WorkspacePathTests(unittest.TestCase):
    def test_existing_character_keeps_old_location(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = root / "characters" / "alice"
            old.mkdir(parents=True)
            path, notice = character_path(root, "alice")
            self.assertEqual(path, old)
            self.assertIsNone(notice)

    def test_new_character_uses_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            path, notice = character_path(folder, "alice")
            self.assertEqual(path, Path(folder) / "workspace" / "characters" / "alice")
            self.assertIn("workspace:", notice)


if __name__ == "__main__":
    unittest.main()