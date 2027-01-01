"""Check the Tekken 8 rule files against the wiki pages they came from.

    python games/tekken8/tools/check_rules.py "Tech recovery" "Guard"     fetch each page with wavu.py first
    python games/tekken8/tools/check_rules.py --missing                   Rule and Technique pages without a file

One page has one file, games/tekken8/rules/<page>.json; tech_recovery.json is the example to copy.
A file fails when a number is not on the page, a section is not accounted for, or a sentence was copied.
It cannot tell whether a rule was understood: someone else still reads it.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RULES = ROOT / "games/tekken8/rules"
CACHE = ROOT / ".checkpoints/wavu"
INVENTORY = ROOT / "games/tekken8/wavu_source_inventory.md"
RELEASED = "2024-01-26"                     # Tekken 8 came out; an older page may describe Tekken 7
TOP = "(top)"                               # the text before the first heading
EDITIONS = ("Tekken 8", "Tekken 7", "may be Tekken 7")
RULE_KEYS = {"id", "section", "rule", "applies", "exceptions", "edition", "game_data"}
COPIED = 12                                 # this many words in a row, the same as the page


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def plain(text):
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def own_text(rule):
    return " ".join([rule["rule"], rule["applies"], rule["exceptions"]])


def structure(doc):
    """Problems that can be seen without the page."""
    out = []
    if set(doc) != {"page", "revision", "edited", "rules", "no_rule"}:
        return ["the file needs exactly: page, revision, edited, rules, no_rule"]
    if not isinstance(doc["revision"], int) or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(doc["edited"])):
        out.append("revision is a whole number and edited is YYYY-MM-DD")
    seen, prefix = set(), slug(doc["page"]).upper() + "-"
    for n, rule in enumerate(doc["rules"], 1):
        if set(rule) != RULE_KEYS or not all(isinstance(v, str) for v in rule.values()):
            out.append("rule %d needs exactly these text fields: %s" % (n, ", ".join(sorted(RULE_KEYS))))
            continue
        if not re.fullmatch(re.escape(prefix) + r"\d\d", rule["id"]) or rule["id"] in seen:
            out.append("%s: ids are %s01, %s02 and so on, each used once" % (rule["id"], prefix, prefix))
        seen.add(rule["id"])
        if not all(rule[k].strip() for k in ("rule", "applies", "exceptions", "game_data")):
            out.append(rule["id"] + ": an empty field; write 'none stated' or 'not checked'")
        if rule["edition"] not in EDITIONS:
            out.append("%s: edition is one of %s" % (rule["id"], ", ".join(EDITIONS)))
        elif rule["edition"] == "Tekken 8" and str(doc["edited"]) < RELEASED:
            out.append(rule["id"] + ": the page is older than Tekken 8, so edition is 'may be Tekken 7'")
    for section, reason in doc["no_rule"].items():
        if len(words(str(reason))) < 3:
            out.append("no_rule, %s: say why in a few words" % section)
    return out


def against_page(doc, page):
    """Problems that need the page; `page` is a snapshot made by wavu.py."""
    out, content = [], page["content"]
    if (doc["page"], doc["revision"], doc["edited"]) != (page["title"], page["revision"], page["edited_at"][:10]):
        out.append("page, revision or date differ from the snapshot: %s, %s, %s" % (page["title"], page["revision"], page["edited_at"][:10]))
    headings = {TOP} | {plain(s["line"]).strip() for s in content["sections"]}
    used = {r["section"] for r in doc["rules"]} | set(doc["no_rule"])
    out += ["section without a rule or a reason: " + h for h in sorted(headings - used)]
    out += ["no such section on the page: " + h for h in sorted(used - headings)]
    shown = plain(content["text"])
    known = numbers(shown) | numbers(content["wikitext"])
    source = " %s " % " ".join(words(shown))
    for rule in doc["rules"]:
        odd = numbers(own_text(rule)) - known
        if odd:
            out.append("%s: not on the page: %s" % (rule["id"], ", ".join(sorted(odd))))
        for field in ("rule", "applies", "exceptions"):
            w = words(rule[field])
            if any(" %s " % " ".join(w[i:i + COPIED]) in source for i in range(len(w) - COPIED + 1)):
                out.append("%s: %s repeats the page word for word; use your own words" % (rule["id"], field))
    return out


def wanted(text):
    """Pages the inventory calls Rule or Technique, redirects followed. The generic movelist has its own file."""
    rows = re.findall(r"^\| \[([^\]]+)\]\([^)]*\) \| ([^|]+) \| \d+ \| [\d-]+ \| (?:Rule|Technique)", text, re.M)
    return sorted({title if target.strip() == "—" else target.split("§")[0].strip() for title, target in rows} - {"Generic movelist"})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pages", nargs="*")
    parser.add_argument("--missing", action="store_true")
    args = parser.parse_args()
    if args.missing:
        pages = wanted(INVENTORY.read_text(encoding="utf-8"))
        left = [p for p in pages if not (RULES / (slug(p) + ".json")).is_file()]
        print("%d of %d pages have no rule file: %s" % (len(left), len(pages), ", ".join(left) or "none"))
        return 0
    if not args.pages:
        parser.error("name at least one page, or use --missing")
    bad = 0
    for title in args.pages:
        path = RULES / (slug(title) + ".json")
        snapshot = CACHE / ("page-%s.json" % hashlib.sha256(title.encode()).hexdigest())
        if not path.is_file() or not snapshot.is_file():
            problems = ["missing file: %s" % (path if not path.is_file() else "fetch the page with wavu.py first")]
        else:
            doc = json.loads(path.read_text(encoding="utf-8"))
            problems = structure(doc) or against_page(doc, json.loads(snapshot.read_text(encoding="utf-8")))
        print("%s: %s" % (title, "%d problem(s)" % len(problems) if problems else "OK, %d rules" % len(doc["rules"])))
        for problem in problems:
            print("  - " + problem)
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
