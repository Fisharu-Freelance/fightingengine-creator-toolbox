"""Offline regression tests for Jessica's private ledger format and coverage."""
import csv
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_assets import FIELDS, HERE, SLOTS, check


class AudioHandoffTests(unittest.TestCase):
    def test_ct010_points_to_audio_review_files(self):
        root = HERE.parents[1]
        catalogue = json.loads((root / "_shared/open_items.json").read_text(encoding="utf-8"))
        ticket, = (item for group in catalogue["groups"] for item in group["items"]
                   if item["id"] == "CT-010")
        for name in ("sounds.md", "sound_table.md", "sources.csv", "test_assets.py"):
            path = HERE / name
            self.assertIn(path.relative_to(root).as_posix(), ticket["read"])
            self.assertTrue(path.is_file(), path)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ledger = Path(directory.name) / "sources.csv"
        self.output = StringIO()
        self.enterContext(redirect_stdout(self.output))

    def write_rows(self, rows):
        with self.ledger.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def test_template_has_no_reviews(self):
        template = HERE / "sources.csv"
        self.assertTrue(check(template))
        self.assertFalse(check(template, "all"))
        self.assertEqual(self.output.getvalue().count(": missing record"), 21)

    def test_unresolved_statuses(self):
        self.write_rows([dict(target="motion/idle.json", status="pending"),
                         dict(target="audio/voice_win.wav", status="rejected")])
        self.assertFalse(check(self.ledger, "all"))
        self.assertIn("motion/idle.json: pending", self.output.getvalue())
        self.assertIn("audio/voice_win.wav: rejected", self.output.getvalue())

    def test_reviewed_scope_and_missing_evidence(self):
        # Field names stand in for private data only in this temporary CSV.
        fields = {key: key for key in FIELDS}
        fields.update(status="reviewed", license="CC0-1.0", reviewed_on="2026-01-01",
                      source_sha256="a" * 64, target_sha256="b" * 64)
        for scope, suffix in (("motion", "json"), ("audio", "wav")):
            rows = [dict(fields, target=f"{scope}/{slot}.{suffix}")
                    for slot in SLOTS[scope].split()]
            self.write_rows(rows)
            self.assertTrue(check(self.ledger, scope))
            self.assertFalse(check(self.ledger, "all"))
            for key, value in (("source", ""), ("evidence", " N/a "), ("rights", "Pending")):
                with self.subTest(scope=scope, field=key):
                    self.write_rows([dict(rows[0], **{key: value}), *rows[1:]])
                    with self.assertRaisesRegex(ValueError, f"incomplete review .*: {key}$"):
                        check(self.ledger, scope)


if __name__ == "__main__":
    unittest.main()
