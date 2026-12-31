"""Check the public JSON shapes without using an engine or private roster."""
from pathlib import Path
import subprocess
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
