"""Tests for the curated Paul regression smoke suite."""
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "07_test" / "tools" / "regression.py"
spec = importlib.util.spec_from_file_location("regression", MODULE_PATH)
regression = importlib.util.module_from_spec(spec)
spec.loader.exec_module(regression)


needs_roster = unittest.skipUnless(
    (ROOT / "03_spec" / "wavu_paul_notes.json").is_file(),
    "needs the private roster (overlay.py apply)",
)


class RegressionSmokeTests(unittest.TestCase):
    def test_paul_smoke_has_a_curated_manifest(self):
        cases = regression.paul_smoke_cases()
        assert 40 <= len(cases) <= 60
        assert len(cases) == len(set(cases))


    @needs_roster
    def test_paul_smoke_cases_exist_in_the_full_suite(self):
        all_names = {
            name
            for tests, *_ in regression.suites()
            for name in tests
        }
        missing = sorted(set(regression.paul_smoke_cases()) - all_names)
        assert not missing, "smoke cases missing from full suite: %s" % ", ".join(missing)


    def test_paul_smoke_contains_each_required_area(self):
        names = regression.paul_smoke_cases()
        required = {
            "floor": "paul floor ",
            "special": "paul special ",
            "tech": "paul tech list ",
            "grounded": "paul grounded ",
            "wall": "paul wall ",
            "break": "paul break ",
            "guard": "paul guard ",
            "defence": "paul armour ",
            "heat": "paul heat ",
            "throw": "paul throw rule ",
            "movement": "paul long run ",
            "takedown": "paul takedown ",
            "reversal": "paul reversal ",
            "air burst": "paul air burst ",
        }
        for area, prefix in required.items():
            assert any(name.startswith(prefix) for name in names), area


    @needs_roster
    def test_paul_smoke_suites_preserve_metadata_and_only_select_paul(self):
        smoke = regression.paul_smoke_suites()
        assert smoke
        assert all(len(suite) >= 3 for suite in smoke)
        selected = [name for tests, *_ in smoke for name in tests]
        assert selected == regression.paul_smoke_cases()
        assert all(name.startswith("paul ") for name in selected)


    @needs_roster
    def test_long_character_suites_have_a_truncated_smoke_manifest(self):
        assert regression.smoke_manifest_gaps() == {}


    @needs_roster
    def test_dummy_smoke_is_bounded_and_resolves_all_cases(self):
        cases = regression.dummy_smoke_cases()
        assert 40 <= len(cases) <= len(regression.paul_smoke_cases())
        assert len(cases) == len(set(cases))
        suites = regression.dummy_smoke_suites()
        assert [name for tests, *_ in suites for name in tests] == cases
        assert all(name.startswith("dummy ") for name in cases)


if __name__ == "__main__":
    unittest.main()
