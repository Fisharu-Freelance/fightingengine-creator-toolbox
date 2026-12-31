"""Every relative link in a tracked Markdown file leads to a tracked file or folder.

Tracked files only: with the private roster applied, a link to a private file would seem to work.
"""
from pathlib import Path
import posixpath
import re
import subprocess
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"\]\(([^)#\s]+)")


def tracked():
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [name for name in out.decode("utf-8").split("\0") if name]


def broken(name, text, known):
    """Relative links in one file that lead nowhere. known = files and their folders."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        for target in LINK.findall(line):
            if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(target)))
            if path not in known:
                out.append("%s:%d -> %s" % (name, number, target))
    return out


class DocumentLinkTests(unittest.TestCase):
    def test_relative_links_lead_to_tracked_files(self):
        files = tracked()
        if not files:
            self.skipTest("needs a Git checkout")
        known = {"."} | set(files) | {folder for name in files for folder in _folders(name)}
        problems = []
        for name in files:
            if name.endswith(".md") and (ROOT / name).is_file():
                problems += broken(name, (ROOT / name).read_text(encoding="utf-8"), known)
        self.assertEqual([], problems)

    def test_finds_a_dead_link_and_ignores_web_links(self):
        known = {"docs/a.md", "docs", "b c.md"}
        text = "[ok](a.md#part) [ok](../b%20c.md) [ok](https://example.com/x)\n[dead](gone.md)"
        self.assertEqual(["docs/a.md:2 -> gone.md"], broken("docs/a.md", text, known))


def _folders(name):
    while "/" in name:
        name = name.rsplit("/", 1)[0]
        yield name


if __name__ == "__main__":
    unittest.main()
