"""Synthetic private evidence tests."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import provenance


class Provenance(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "private-name.bin"
        self.source.write_bytes(b"abc")
        self.target = self.root / "records" / "one.json"
        self.options = dict(inputs=[("disc", self.source)], tools=[("Reader", "2")],
                            statement="I made this fixture.", platform="PC",
                            release="Demo 1", outputs=["raw", "normalized"])

    def test_cli_and_library(self):
        args = [str(self.target), "--input", "disc", str(self.source),
                "--statement", "I made this fixture.", "--platform", "PC",
                "--release", "Demo 1", "--tool", "Reader", "2",
                "--output", "normalized", "--output", "raw"]
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            provenance.main(args)
        self.assertFalse(self.target.parent.exists())
        provenance.main(args + ["--confirm-local-use"])
        other = self.root / "two.json"
        record = provenance.write_manifest(other, confirm_local_use=True, **self.options)
        self.assertEqual(other.read_bytes(), self.target.read_bytes())
        self.assertEqual(json.loads(other.read_bytes()), record)
        self.assertEqual(record["inputs"], {"disc": {
            "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}})
        for key in ("statement", "platform", "release"):
            self.assertEqual(record[key], self.options[key])
        self.assertEqual(record["tools"], {"Reader": "2"})
        self.assertEqual(record["outputs"], ["normalized", "raw"])
        self.assertNotIn(b"private-name", other.read_bytes())
        self.assertNotIn(b"abc", other.read_bytes())

    def test_refusals_leave_no_record(self):
        with self.assertRaises(ValueError):
            provenance.write_manifest(self.target, **self.options)
        for changes in (dict(statement=" "), dict(statement="password: sample"),
                        dict(outputs=["https://example.invalid"]),
                        dict(tools=[("Reader", "token=example")]),
                        dict(inputs=self.options["inputs"] * 2),
                        dict(inputs=[("missing", self.root / "absent")])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                provenance.write_manifest(self.target, confirm_local_use=True,
                                          **{**self.options, **changes})
        self.assertFalse(self.target.parent.exists())
        with self.assertRaises(ValueError):
            provenance.write_manifest(provenance.ROOT / "private.json",
                                      confirm_local_use=True, **self.options)
        with self.assertRaises(FileExistsError):
            provenance.write_manifest(self.source, confirm_local_use=True, **self.options)
        self.assertEqual(self.source.read_bytes(), b"abc")
