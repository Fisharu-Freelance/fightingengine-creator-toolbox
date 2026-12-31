"""Offline CT-007 checks. No local tester results are loaded."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_ct007 as validator


def page(*rows):
    return "const G=" + json.dumps([["section", "", rows]]) + ";"


ROW = ["A1", 1, "input", "expected"]


class ChecklistTests(unittest.TestCase):
    @unittest.skipUnless((validator.ROOT / "paul" / "test_checklist.html").is_file(), "needs the private roster (overlay.py apply)")
    def test_repository_templates(self):
        for name, ids in validator.IDS.items():
            with self.subTest(name=name):
                html = (validator.ROOT / name / "test_checklist.html").read_text(encoding="utf-8")
                states, errors = validator.check(html, set(ids.split()))
                if name == "paul":
                    # ae352a0 reused Heat Burst's O9 for hit sounds. The edit list
                    # gives sounds no separate ID, so saved O9 marks are ambiguous.
                    self.assertEqual(["duplicate ID O9"], errors)
                    self.assertEqual("NOT RUN", states["AA1"])
                else:
                    self.assertEqual([], errors)
                self.assertEqual({"NOT RUN"}, set(states.values()))

    def test_identity_and_fields(self):
        for rows, message in (
            ([ROW, ROW], "duplicate ID"),
            ([["X", *ROW[1:]]], "missing ID"),
            ([ROW, ["X", *ROW[1:]]], "unexpected ID"),
            ([["A1", True, "input", "expected"]], "flag"),
            ([["A1", 0, " ", "expected"]], "requires action"),
            ([["A1", 0, "input", None]], "expected result"),
        ):
            with self.subTest(rows=rows):
                self.assertIn(message, str(validator.check(page(*rows), {"A1"})[1]))

    def test_malformed_input(self):
        for html in ("", "const G=run();", page(ROW[:-1]), page(["", *ROW[1:]])):
            with self.assertRaises(ValueError):
                validator.check(html, {"A1"})
        for saved in ("[]", '{"A1":{},"A1":{}}', '{"A1":{"r":"","r":"ok"}}'):
            with self.assertRaises(ValueError):
                validator.check(page(ROW), {"A1"}, saved)

    def test_marks(self):
        for mark, state in (({"n": "note"}, "NOT RUN"), ({"r": ""}, "NOT RUN"),
                            ({"r": "skip"}, "NOT RUN (skip)"), ({"r": "ok"}, "reported ok"),
                            ({"r": "bad", "n": "missed"}, "reported bad")):
            saved = json.dumps({"_version": "QA", "A1": mark})
            self.assertEqual(({"A1": state}, []), validator.check(page(ROW), {"A1"}, saved))

    def test_invalid_evidence(self):
        for saved in ({"X": {}}, {"_version": " "}, {"A1": None}, {"A1": {"status": "ok"}},
                      {"A1": {"r": "PASS"}}, {"A1": {"n": 1}}, {"A1": {"r": "bad", "n": " "}}):
            with self.subTest(saved=saved):
                self.assertTrue(validator.check(page(ROW), {"A1"}, json.dumps(saved))[1])


if __name__ == "__main__":
    unittest.main()
