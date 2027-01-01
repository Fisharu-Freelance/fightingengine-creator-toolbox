"""Offline tests for the Tekken 8 wiki reader."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit

READER = Path(__file__).resolve().parents[2] / "games/tekken8/tools/wavu.py"


class WavuReaderTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(READER.is_file(), f"missing reader: {READER.name}")
        spec = importlib.util.spec_from_file_location("wavu_reader", READER)
        self.wavu = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.wavu)
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.cache = Path(work.name)
        self.requests = []
        self.answers = []
        self.reader = self.wavu.Reader(self.cache, transport=self.answer, clock=lambda: 5,
                                       sleep=lambda seconds: self.sleeps.append(seconds))
        self.sleeps = []

    def answer(self, request):
        self.requests.append(parse_qs(urlsplit(request.full_url).query))
        return self.answers.pop(0)

    def test_caches_render_and_matching_revision_date(self):
        self.answers.extend([
            {"query": {"redirects": [{"from": "Alias", "to": "Test", "tofragment": "Test section"}],
                       "pages": [{"title": "Test"}]}},
            {"parse": {"title": "Test", "revid": 19, "wikitext": "Text", "sections": [], "text": "<p>Text</p>"}},
            {"query": {"pages": [{"title": "Test", "revisions": [{"revid": 19, "timestamp": "2026-01-02T03:04:05Z"}]}]}}
        ])
        page = self.reader.page("Alias")
        self.assertEqual(("Test", "Test section", 19, "2026-01-02T03:04:05Z"),
                         (page["title"], page["fragment"], page["revision"], page["edited_at"]))
        self.assertEqual(["19"], self.requests[-1]["revids"])
        self.assertTrue(page["fetched_at"].endswith("+00:00"))
        self.assertEqual(page, self.reader.page("Alias"))
        self.assertEqual(3, len(self.requests))
        self.assertEqual([1, 1], self.sleeps)
        cached = [json.loads(path.read_text(encoding="utf-8")) for path in self.cache.glob("*.json")]
        self.assertEqual(3, len(cached))
        self.assertTrue(all(item["fetched_at"] and item["response"] for item in cached))

    def test_missing_page_fails_without_a_parse_call(self):
        self.answers.append({"query": {"pages": [{"title": "Missing", "missing": True}]}})
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.reader.page("Missing")
        self.assertEqual(1, len(self.requests))

    def test_move_export_preserves_duplicate_ids_and_caches(self):
        self.answers.append({"cargoquery": [{"title": {"id": "Example-1", "input": "1"}},
                                             {"title": {"id": "Example-1", "input": "2"}}]})
        snapshot = self.reader.moves("Example-")
        self.assertEqual(["1", "2"], [row["input"] for row in snapshot["rows"]])
        self.assertIsNone(snapshot["revision"])
        self.assertIsNone(snapshot["edited_at"])
        self.assertEqual(["id LIKE 'Example-%'"], self.requests[0]["where"])
        self.assertEqual(snapshot, self.reader.moves("Example-"))
        self.assertEqual(1, len(self.requests))

    def test_rejects_nonliteral_prefix_before_network(self):
        with self.assertRaises(ValueError):
            self.reader.moves("%'")
        self.assertEqual([], self.requests)

    def test_api_error_is_not_served_as_a_cached_success(self):
        self.answers.extend([{"error": {"code": "maxlag"}}, {"cargoquery": []}])
        with self.assertRaisesRegex(ValueError, "maxlag"):
            self.reader.moves("Example-")
        self.assertEqual([], self.reader.moves("Example-")["rows"])
        self.assertEqual(2, len(self.requests))


if __name__ == "__main__":
    unittest.main()
