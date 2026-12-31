"""Check the public JSON shapes without using an engine or private roster."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import json
import hashlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from _shared.tools import schema


class SchemaTests(unittest.TestCase):
    def test_public_files_match_their_schemas(self):
        for kind, pattern in (
            ("mechanic", "_shared/mechanics/*.json"),
            ("recipe", "characters/_template/recipe.json"),
            ("route", "games/*/route.json"),
            ("adapter", "games/*/adapter.json"),
        ):
            files = sorted(ROOT.glob(pattern))
            self.assertTrue(files, pattern)
            spec = schema.read_json(ROOT / "schemas" / (kind + ".schema.json"))
            for path in files:
                with self.subTest(path=path.relative_to(ROOT).as_posix()):
                    self.assertEqual(schema.schema_kind(path), kind)
                    self.assertEqual(schema.validate(schema.read_json(path), spec), [])

    def test_object_reports_required_nested_and_extra_fields(self):
        spec = {"type": "object", "required": ["name"], "additionalProperties": False,
                "properties": {"codes": {"items": {"type": "integer"}}}}
        self.assertEqual(schema.validate({"codes": [2.0, True], "other": 0}, spec), [
            "$.name: required", "$.codes[1]: expected integer", "$.other: additional property",
        ])

    def test_patterns_unions_and_json_enum_equality(self):
        spec = {"type": ["null", "string"], "pattern": "^[a-z]+$"}
        self.assertEqual(schema.validate(None, spec), [])
        self.assertEqual(schema.validate("abc", spec), [])
        self.assertEqual(schema.validate("a2", spec), ["$: pattern mismatch"])
        options = {"enum": [{"values": [1]}]}
        self.assertEqual(schema.validate({"values": [1.0]}, options), [])
        self.assertEqual(schema.validate({"values": [True]}, options), ["$: not an allowed value"])

    def test_pipeline_validate_runs_without_site_packages(self):
        path = "characters/_template/recipe.json"
        result = subprocess.run([sys.executable, "-S", str(ROOT / "pipeline.py"), "validate", path],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), path + ": valid")

    def test_manifest_builder_emits_schema_valid_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "skeleton.json").write_text("[]", encoding="utf-8")
            (root / "clips").mkdir()
            (root / "clips" / "jab.json").write_text("{}", encoding="utf-8")
            (root / "walk.psa").write_bytes(b"anim")
            (root / "body.glb").write_bytes(b"mesh")
            result = subprocess.run(
                [sys.executable, "-S", str(ROOT / "01_extract/build_manifest.py"), str(root)],
                capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            spec = schema.read_json(ROOT / "schemas/manifest.schema.json")
            self.assertEqual([], schema.validate(manifest, spec))
            self.assertEqual("skeleton.json", manifest["skeleton"])
            self.assertEqual(["clips/jab.json", "walk.psa"], manifest["clips"])
            self.assertEqual(["texture", "audio"], manifest["missing"])
            self.assertEqual({"mesh": 1, "anim": 1, "data": 2}, manifest["counts"])
            for entry in manifest["files"]:
                self.assertEqual(hashlib.sha1((root / entry["path"]).read_bytes()).hexdigest(), entry["sha1"])
            self.assertIn("Missing: texture, audio", result.stdout)
            self.assertIn("No texture files found", (root / "missing.md").read_text(encoding="utf-8"))

    def test_external_manifest_and_moves_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"root": "/source", "counts": {}, "files": [],
                                            "skeleton": None, "clips": [], "missing": []}), encoding="utf-8")
            result = subprocess.run([sys.executable, "-S", str(ROOT / "pipeline.py"), "validate", str(manifest)],
                                    capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(": valid", result.stdout)
            moves = root / "moves.csv"
            moves.write_text("input,clip,name\n 1 , jab , preserve spaces \n", encoding="utf-8")
            rows, header_errors = schema.read_moves(moves, schema.read_json(ROOT / "schemas/moves.schema.json"))
            self.assertEqual([], header_errors)
            self.assertEqual([{"input": " 1 ", "clip": " jab ", "name": " preserve spaces "}], rows)
            result = subprocess.run([sys.executable, "-S", str(ROOT / "pipeline.py"), "validate", str(moves)],
                                    capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn(": valid", result.stdout)

    def test_manifest_rejects_nonrelative_file_and_clip_paths(self):
        spec = schema.read_json(ROOT / "schemas/manifest.schema.json")
        for path in ("/absolute.psa", "C:/absolute.psa", "..\\outside.psa", "clips/../outside.psa"):
            with self.subTest(path=path):
                data = dict(root="/source", counts={}, clips=[path], skeleton="prefix-skeleton.json",
                            missing=[], files=[dict(path=path, type="anim", size=1, sha1="0" * 40)])
                errors = schema.validate(data, spec)
                self.assertCountEqual(["$.files[0].path", "$.skeleton", "$.clips[0]"],
                                 [error.split(":", 1)[0] for error in errors])

    def test_moves_csv_requires_strict_known_header(self):
        with tempfile.TemporaryDirectory() as folder:
            moves = Path(folder) / "moves.csv"
            moves.write_text("input,clip,unknown\n1,jab,x\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-S", str(ROOT / "pipeline.py"), "validate", str(moves)],
                                    capture_output=True, text=True)
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn("unknown", result.stdout)
            moves.write_text("input,clip\n1\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-S", str(ROOT / "pipeline.py"), "validate", str(moves)],
                                    capture_output=True, text=True)
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn("missing cells", result.stdout)

    def test_existing_move_column_variants(self):
        spec = schema.read_json(ROOT / "schemas/moves.schema.json")
        path = ROOT / "characters/_template/moves.csv"
        rows, errors = schema.read_moves(path, spec)
        self.assertTrue(rows)
        self.assertEqual([], errors + schema.validate(rows, spec))
        with tempfile.TemporaryDirectory() as folder:
            moves = Path(folder) / "moves.csv"
            moves.write_text("input;clip;form;stun;launch\n# note\n1;jab;base;5;no\n", encoding="utf-8")
            rows, errors = schema.read_moves(moves, spec)
            self.assertEqual([], errors + schema.validate(rows, spec))
            self.assertEqual(1, len(rows))


if __name__ == "__main__":
    unittest.main()
