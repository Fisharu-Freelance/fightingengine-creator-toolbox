"""Tests for the repository-only QA4 preflight."""
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa4_preflight


class QA4PreflightTests(unittest.TestCase):
    def test_current_repository_prerequisites_pass(self):
        self.assertEqual([], qa4_preflight.check())

    def test_blank_worksheet_contract(self):
        template = (qa4_preflight.ROOT / qa4_preflight.WORKSHEET).read_text(encoding="utf-8")
        first = next(line for line in template.splitlines() if line.startswith("| 1 |"))
        for old, new, diagnostic in (
            (first, "", "17 data rows"),
            (first, first + "\n" + first, "17 data rows"),
            ("| 17 | QA4-18", "| 16 | QA4-18", "row 17"),
            ("| 14 | QA4-14", "| 14 | QA4-15", "row 14"),
            (first, first.replace(first.split("|")[4], " "), "stop condition"),
            (first, first.replace("NOT RUN", "PASS"), "NOT RUN"),
            (first, first[:-1] + "example-id |", "blank result IDs"),
            ("| QA4-16 |", "| QA4-17 |", "QA4-16"),
            ("| Class |", "| |", "Result log"),
            ("| NOT RUN |", "| PASS |", "result log must be blank"),
        ):
            with self.subTest(diagnostic=diagnostic):
                changed = template.replace(old, new, 1)
                errors = qa4_preflight.check_worksheet(changed)
                self.assertIn(diagnostic, "\n".join(errors))
                self.assertNotIn("example-id", "\n".join(errors))

    def test_missing_runbook_command_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for relative in qa4_preflight.REQUIRED:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(".\\pipeline\n", encoding="utf-8")
            (root / "_shared" / "qa4_fresh_install_runbook.md").write_text(
                "manual editor .\\pipeline\n", encoding="utf-8"
            )
            errors = qa4_preflight.check(root)
            self.assertTrue(any("system --measure" in error for error in errors))

    def test_prohibited_asset_extension_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for relative in qa4_preflight.REQUIRED:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("manual editor\n", encoding="utf-8")
            (root / "_shared" / "qa4_fresh_install_runbook.md").write_text(
                "manual editor .\\pipeline .\\pipeline system --measure "
                ".\\pipeline dummy python 07_test/tools/qa4_preflight.py\n"
                "game.iso\n", encoding="utf-8"
            )
            errors = qa4_preflight.check(root)
            self.assertTrue(any("prohibited asset" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
