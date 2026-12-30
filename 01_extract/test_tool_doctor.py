"""Synthetic tool checks. No extractors or game files needed."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tool_doctor


TOOL = dict(name="Example", executable="example-tool", expected_version="2.x",
            install_url="https://example.org/tools", verify="example-tool --version",
            manual="Open the exported folder.")


class DoctorTests(unittest.TestCase):
    def test_report_in_manifest_order(self):
        module = dict(TOOL, name="Library", module="example_module")
        del module["executable"]
        manifest = {"tools": [TOOL, module, dict(TOOL, name="Extra", required=False)]}
        with patch("shutil.which", side_effect=["found", None]), patch(
                "importlib.util.find_spec", return_value=None) as lookup:
            lines, missing = tool_doctor.report(manifest)
        lookup.assert_called_once_with("example_module")
        self.assertTrue(missing)
        self.assertEqual(lines[::5], ["OK Example (example-tool on PATH)",
                                      "MISSING Library (Python module example_module)",
                                      "OPTIONAL Extra (example-tool on PATH)"])
        for field in ("install_url", "expected_version", "verify", "manual"):
            self.assertIn(TOOL[field], "\n".join(lines[:5]))

    def test_reject_before_lookup(self):
        module = dict(TOOL, module="parent.child")
        del module["executable"]
        with patch("shutil.which") as which, patch("importlib.util.find_spec") as lookup:
            for invalid in [None, {}, module, dict(TOOL, required="false"),
                            dict(TOOL, executable="../tool"), dict(TOOL, module="x"),
                            dict(TOOL, verify="a\nb"), dict(TOOL, install_url="file:///x"),
                            dict(TOOL, manual=" "), dict(TOOL, requird=False)]:
                with self.subTest(tool=invalid), self.assertRaises(ValueError):
                    tool_doctor.report({"tools": [TOOL, invalid]})
            which.assert_not_called()
            lookup.assert_not_called()

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tools.json"

            def run(data):
                path.write_text(data, encoding="utf-8")
                return subprocess.run([sys.executable, tool_doctor.__file__, str(path)],
                                      cwd=folder, text=True, capture_output=True)

            for required, code in [(True, 1), (False, 0)]:
                tool = dict(TOOL, executable="synthetic_absent_tool_7941", required=required,
                            verify=f'"{sys.executable}" -c "open(\'ran\', \'w\')"')
                data = json.dumps({"tools": [tool]})
                result = run(data)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stdout, run(data).stdout)
                self.assertIn(tool["verify"], result.stdout)
                self.assertFalse((path.parent / "ran").exists())
            for data in ["{", "[]", '{"tools":[]}', '{"tools":[],"tools":[]}']:
                result = run(data)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
