"""Offline Q1 report tests. No engine or editor required."""
import io
import sys
import unittest
from contextlib import redirect_stdout
from os.path import abspath, dirname
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, dirname(abspath(__file__)))
import q1


@unittest.skipUnless((Path(__file__).resolve().parents[1] / "baseline.txt").is_file(), "needs the private roster (overlay.py apply)")
class ReportTests(unittest.TestCase):
    def run_report(self, change=None, busy=False):
        rows = Path(q1.regression.BASE).read_text(encoding="utf-8").splitlines()

        def replay(only):
            result = list(reversed(q1.selected(rows, only)))
            if change and only == "air throw":
                change(result)
            return result

        output = io.StringIO()
        with patch.object(q1, "configure_stage"), redirect_stdout(output), \
                patch.object(q1.regression.M, "preflight", return_value=(["busy"] if busy else [], [])), \
                patch.object(q1.regression, "report", side_effect=replay) as report:
            status = q1.main()
        self.assertIn("MANUAL EDITOR", output.getvalue())
        return status, output.getvalue(), report.call_count

    def test_order_independent(self):
        status, output, calls = self.run_report()
        self.assertEqual((status, calls), (0, 3))
        self.assertEqual(output.count("UNCHANGED"), 3)

    def test_differences_and_missing_projects(self):
        for change in (list.clear, list.pop, lambda rows: rows.append(rows[0]),
                       lambda rows: rows.insert(0, rows.pop() + " changed")):
            status, output, calls = self.run_report(change)
            self.assertEqual((status, calls), (1, 3))
            self.assertIn("DIFF | air throw", output)

    def test_busy(self):
        status, output, calls = self.run_report(busy=True)
        self.assertEqual((status, calls), (2, 0))
        self.assertIn("BLOCKED", output)

    def test_air_throw_coverage(self):
        rows = Path(q1.regression.BASE).read_text(encoding="utf-8").splitlines()
        names = {row.partition(" | ")[0] for row in q1.selected(rows, "air throw")}
        for fighter in ("donald", "powered_akira", "zaki"):
            for suffix in ("", " broken", ", both keys"):
                self.assertIn(fighter + " air throw" + suffix, names)


if __name__ == "__main__":
    unittest.main()
