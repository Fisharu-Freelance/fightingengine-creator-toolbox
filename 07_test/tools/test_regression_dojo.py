import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))
import regression


@unittest.skipUnless((ROOT / "03_spec" / "wavu_paul_notes.json").is_file(), "needs the private roster (overlay.py apply)")
class DojoFallbackTests(unittest.TestCase):
    def setUp(self):
        self.original_dojo = regression.M.DOJO
        self.temp = tempfile.TemporaryDirectory()
        regression.M.DOJO = str(Path(self.temp.name) / "missing" / "stage.json")

    def tearDown(self):
        regression.M.DOJO = self.original_dojo
        self.temp.cleanup()

    def break_suites(self, suites):
        return [suite for suite in suites if any(name.startswith("paul break ") for name in suite[0])]

    def test_missing_dojo_builds_simulator_only_stage_paths(self):
        suites = regression.suites()
        breaks = self.break_suites(suites)
        breaks = [suite for suite in breaks if "paul break " in next(iter(suite[0]))]
        self.assertEqual(len(breaks), 3)
        self.assertTrue(all(len(suite) == 5 for suite in breaks))
        paths = {suite[4] for suite in breaks if len(suite) > 4}
        self.assertEqual(len(paths), 2)
        for path in paths:
            self.assertTrue(os.path.isfile(path))
            with open(path, encoding="utf-8") as source:
                self.assertIn("arena", json.load(source))
        suites.close()
        self.assertTrue(all(not os.path.exists(path) for path in paths))

    def test_fallback_rules_match_builder_and_hard_stage_changes_durability(self):
        suites = regression.suites()
        stage = next(suite[4] for suite in self.break_suites(suites) if len(suite) > 4 and any("hard wall" in name for name in suite[0]))
        with open(stage, encoding="utf-8") as source:
            hard = json.load(source)
        builder_path = ROOT / "04_blender" / "tools" / "build_dojo.py"
        spec = importlib.util.spec_from_file_location("build_dojo_for_test", builder_path)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        expected = {"arena": {}}
        builder.rules(expected)
        self.assertEqual(hard["arena"]["walls"], expected["arena"]["walls"])
        self.assertEqual(hard["arena"]["wall_durability"][0], 200)
        self.assertEqual(hard["hazards"], expected["hazards"])
        self.assertEqual(hard["motions"], expected["motions"])
        self.assertEqual(hard["arena"]["wall_durability"][0], 200)
        suites.close()

    def test_report_passes_fallback_stage_paths_and_announces_limitation(self):
        calls = []

        def run(tests, half, **kwargs):
            calls.append(kwargs.get("stage"))
            calls[-1] = kwargs.get("stage") if kwargs.get("stage") is not None else "default"
            if calls[-1] != "default":
                self.assertTrue(os.path.isfile(calls[-1]))
            return {name: {"trace": [{"fighters": [
                {"health": 100, "state": "idle", "humanoid_points": {"pelvis": [0, 0]}},
                {"health": 100, "state": "idle", "humanoid_points": {"pelvis": [0, 0]}},
            ]}]} for name in tests}

        output = io.StringIO()
        with mock.patch.object(regression.M, "run", side_effect=run), contextlib.redirect_stdout(output):
            regression.report(only="paul break")
        self.assertEqual(len(calls), 4)
        dojo_paths = [path for path in calls if path != "default"]
        self.assertEqual(len(dojo_paths), 3)
        self.assertEqual(len(set(dojo_paths)), 2)
        self.assertIn("simulator-only", output.getvalue().lower())
        self.assertIn("plugin", output.getvalue().lower())

    def test_smoke_suites_keep_temp_stages_until_report_finishes(self):
        paths = []

        def run(tests, half, **kwargs):
            path = kwargs.get("stage")
            if path and path != regression.M.CAGE:
                self.assertTrue(os.path.isfile(path))
                paths.append(path)
            return {name: {"trace": [{"fighters": [
                {"health": 100, "state": "idle", "humanoid_points": {"pelvis": [0, 0]}},
                {"health": 100, "state": "idle", "humanoid_points": {"pelvis": [0, 0]}},
            ]}]} for name in tests}

        output = io.StringIO()
        with mock.patch.object(regression.M, "run", side_effect=run), contextlib.redirect_stdout(output):
            regression.report(smoke="paul")
        self.assertTrue(paths)
        self.assertTrue(all(not os.path.exists(path) for path in paths))
        self.assertIn("simulator-only", output.getvalue().lower())

    def test_system_measure_counts_suites_without_leaking_stage_files(self):
        sys.path.insert(0, str(ROOT / "07_test" / "tools"))
        try:
            import check_system

            areas, starts = check_system.areas()
        finally:
            sys.path.pop(0)
        self.assertIn("paul break", areas)
        self.assertGreater(starts, 0)

    def test_existing_dojo_path_is_passed_through_unchanged(self):
        existing = Path(self.temp.name) / "stage.json"
        builder_path = ROOT / "04_blender" / "tools" / "build_dojo.py"
        spec = importlib.util.spec_from_file_location("build_dojo_existing_test", builder_path)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        fixture = {"arena": {}}
        builder.rules(fixture)
        existing.write_text(json.dumps(fixture), encoding="utf-8")
        regression.M.DOJO = str(existing)
        suites = regression.suites()
        paul_breaks = [suite for suite in self.break_suites(suites) if "paul break " in next(iter(suite[0]))]
        self.assertTrue(all(len(suite) == 5 for suite in paul_breaks))
        suites.close()


if __name__ == "__main__":
    unittest.main()
