"""Keep the files that agents load small, and every file the map names real.

Limits: AGENTS.md 1,300 words, CLAUDE.md and KNOWLEDGE.md 40 lines, a stage contract 80 lines,
any file in the "Load" column of the AGENTS.md map 2,500 words. OVER lists the files that are too
large today, each with a ceiling. They may shrink but not grow; when one fits, remove its row.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORDS, CONTRACT_LINES = 2500, 80
OVER = {                                                      # ceilings: a little above the size on 31 Dec 2026
    "01_extract/CONTRACT.md": 150,                            # lines
    "games/tekken8/system_mechanics.md": 4200,                # words, from here on
    "games/bloody_roar_extreme/system_mechanics.md": 4200,
    "games/kof_maximum_impact/system_mechanics.md": 3900,
}
PRIVATE = "characters/<name>/"                                # fighters live in the private roster


def words(path):
    return len(path.read_text(encoding="utf-8").split())


def lines(path):
    return len(path.read_text(encoding="utf-8").splitlines())


def load_map(text):
    """Every path in the Load column, with the placeholders still in it."""
    table = text.split("## What to load", 1)[1].split("\n## ", 1)[0]
    rows = [row.split("|") for row in table.splitlines() if row.startswith("|")][2:]
    return [p for row in rows for p in re.findall(r"`([^`]+\.md)`", row[2])]


def expand(name):
    return sorted(ROOT.glob(name.replace("<game>", "*"))) if "<game>" in name else [ROOT / name]


def too_large(path, size, limit):
    name = path.relative_to(ROOT).as_posix()
    allowed = OVER.get(name, limit)
    return ["%s: %d, at most %d" % (name, size, allowed)] if size > allowed else []


class ContextBudgetTests(unittest.TestCase):
    def test_entry_files_are_short(self):
        self.assertLessEqual(words(ROOT / "AGENTS.md"), 1300)
        for name in ("CLAUDE.md", "KNOWLEDGE.md"):
            self.assertLessEqual(lines(ROOT / name), 40, name)

    def test_stage_contracts_are_short(self):
        contracts = sorted(ROOT.glob("0*_*/CONTRACT.md"))
        self.assertTrue(contracts)
        self.assertEqual([], [x for p in contracts for x in too_large(p, lines(p), CONTRACT_LINES)])

    def test_mapped_files_exist_and_are_short(self):
        names = load_map((ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertGreater(len(names), 10)
        problems = []
        for name in names:
            if name.startswith(PRIVATE):
                continue
            found = expand(name)
            if not found or not all(p.is_file() for p in found):
                problems.append(name + ": missing")
                continue
            for path in found:
                if path.name != "CONTRACT.md":                # counted in lines above
                    problems += too_large(path, words(path), WORDS)
        self.assertEqual([], problems)

    def test_knowledge_index_names_real_files(self):
        text = (ROOT / "KNOWLEDGE.md").read_text(encoding="utf-8")
        names = re.findall(r"`(0\d_[^`]+/references/[^`]+\.md)`", text)
        self.assertTrue(names)
        self.assertEqual([], [n for n in names if not (ROOT / n).is_file()])
        listed = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("0*_*/references/*.md")}
        self.assertEqual(set(), listed - set(names), "reference files missing from the index")

    def test_exceptions_are_still_needed(self):
        for name in OVER:
            path = ROOT / name
            size, limit = (lines(path), CONTRACT_LINES) if path.name == "CONTRACT.md" else (words(path), WORDS)
            self.assertGreater(size, limit, name + " fits now: remove its row from OVER")


if __name__ == "__main__":
    unittest.main()
