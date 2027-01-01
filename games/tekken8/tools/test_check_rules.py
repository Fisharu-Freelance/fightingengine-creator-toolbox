"""Offline tests for the rule checker, and a structure check of every rule file in the repository."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rules as C

PAGE = {"title": "Test page", "revision": 7, "edited_at": "2026-01-02T03:04:05Z", "content": {
    "sections": [{"line": "Window"}, {"line": "History"}], "wikitext": "The window is 10 frames.",
    "text": "<p>The window is 10 frames and it opens as soon as the fighter touches the floor again.</p>"}}
DOC = {"page": "Test page", "revision": 7, "edited": "2026-01-02", "no_rule": {"(top)": "only an introduction", "History": "about older games"},
       "rules": [{"id": "TEST_PAGE-01", "section": "Window", "rule": "There are 10 frames to press.", "applies": "everyone",
                  "exceptions": "none stated", "edition": "Tekken 8", "game_data": "not checked"}]}


class CheckRulesTests(unittest.TestCase):
    def problems(self, **rule):
        doc = copy.deepcopy(DOC)
        doc["rules"][0].update(rule)
        return C.structure(doc) or C.against_page(doc, PAGE)

    def test_good_file_passes(self):
        self.assertEqual([], self.problems())

    def test_number_not_on_the_page(self):
        self.assertIn("12", self.problems(rule="There are 12 frames to press.")[0])

    def test_copied_sentence(self):
        text = "The window is 10 frames and it opens as soon as the fighter touches the floor."
        self.assertIn("word for word", self.problems(rule=text)[0])

    def test_sections(self):
        doc = copy.deepcopy(DOC)
        del doc["no_rule"]["History"]
        self.assertIn("History", C.against_page(doc, PAGE)[0])
        self.assertIn("no such section", " ".join(self.problems(section="Widow")))

    def test_fields_ids_and_edition(self):
        for change in ({"id": "TEST-1"}, {"exceptions": ""}, {"edition": "Tekken 9"}, {"extra": "x"}):
            self.assertTrue(self.problems(**change), change)
        old = dict(copy.deepcopy(DOC), edited="2022-01-02")
        self.assertIn("older than Tekken 8", C.structure(old)[0])

    def test_wrong_revision(self):
        self.assertTrue(C.against_page(dict(DOC, revision=8), PAGE))

    def test_inventory_follows_redirects(self):
        pages = C.wanted(C.INVENTORY.read_text(encoding="utf-8"))
        self.assertIn("Guard", pages)
        self.assertNotIn("Low parry", pages)
        self.assertNotIn("Ranked", pages)

    def test_files_in_the_repository(self):
        files = sorted(C.RULES.glob("*.json"))
        self.assertTrue(files, "no rule files found")
        pages = set(C.wanted(C.INVENTORY.read_text(encoding="utf-8")))
        for path in files:
            doc = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(path.name):
                self.assertEqual([], C.structure(doc))
                self.assertEqual(path.stem, C.slug(doc["page"]))
                self.assertIn(doc["page"], pages)


if __name__ == "__main__":
    unittest.main()
