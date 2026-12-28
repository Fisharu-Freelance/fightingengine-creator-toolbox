"""Compare a fighter's extracted moves with a frame data page of the wiki, saved as a markdown table.

    python games/bloody_roar_extreme/tools/compare_wiki.py characters/alice/moves.csv "<page>.md"

The game's data counts (user's rule); the page only fills gaps and shows reading errors. Columns of the page: Input, Dmg, Attr, Su, Ac, Rec,
HS, Notes. "While ducking" on the page = lying down here. The page counts start-up without the first active frame (moves.csv: start = Su + 1) and hit stun as stun + 6, at least 16.
Prints: moves that differ, moves only one side has, and the notes, which hold what the game's table doesn't name (crush, airborne frames).
"""
import csv
import re
import sys

WHERE = {"wr.": "run", "j.": "air", "bt.": "back"}


def page(path):
    for line in open(path, encoding="utf-8"):
        c = [x.strip() for x in line.strip().strip("|").split(" | ")] if line.startswith("|") else []
        if line.startswith("| Move "):
            head = c
        elif c and not line.startswith("|---"):
            c = [x.strip() for x in re.split(r"(?<!\\)\|", line.strip()[1:-1])]
            yield dict(zip(head, c))


def key(m):
    """(from, input) as in moves.csv."""
    i, name = m["Input"], m["Input (name)"]
    if "ducking" in i:
        return "lying", i[0]
    if "downed" in i:
        return "floor", i.split()[0]
    if "backturned" in i:
        return "back", i.split()[0].replace("5", "")
    for k, v in WHERE.items():
        if i.startswith(k):
            return v, i[len(k):].replace("5", "").split("/")[-1]
    if re.match(r"7/8/9", i):
        return "jump", "8" + i[-1]
    if re.match(r"66[PKB]$", i):
        return "dash", i[-1]
    if re.match(r"\d{2,}", i):
        return "motion", " ".join(i)
    return "stand", i.replace("5", "")


def number(x):
    return int(x) if re.fullmatch(r"\d+", x or "") else None


def main(moves, wiki):
    mine = {}
    for r in csv.DictReader(open(moves, encoding="utf-8")):
        for x in r["input"].split(" | "):
            mine.setdefault((r["from"], x), r)
    seen, same, diff, only, notes = set(), 0, [], [], []
    for m in page(wiki):
        k = key(m)
        r = mine.get(k)
        if m.get("Notes"):
            notes.append("%-8s %-10s %s" % (k + (m["Notes"],)))
        if not r:
            only.append("%s (%s)" % (m["Move"], m["Input"]))
            continue
        seen.add(r["id"])
        start, end, frames = (number(r[c]) for c in ("start", "end", "frames"))
        want = {"power": (number(m["Dmg"]), number(r["damage"])), "start-up": (number(m["Su"]), start and start - 1),
                "active": (number(m["Ac"]), start and end - start + 1), "recovery": (number(m["Rec"]), start and frames - 1 - end),
                "hit stun": (number(m["HS"]), number(r["stun"]) and max(16, number(r["stun"]) + 6))}
        bad = ["%s wiki %s, game %s" % (n, a, b) for n, (a, b) in want.items() if a is not None and b is not None and a != b]
        if bad:
            diff.append("%-8s %-10s %s" % (k + ("; ".join(bad),)))
        else:
            same += 1
    print("%d moves agree in power, start-up, active frames, recovery and hit stun" % same)
    print("\nDIFFERENT\n  " + "\n  ".join(diff or ["none"]))
    print("\nONLY ON THE PAGE\n  " + "\n  ".join(only or ["none"]))
    print("\nONLY IN THE GAME'S TABLE\n  " + "\n  ".join(["%s %s %s" % (r["id"], r["from"], r["input"]) for r in {x["id"]: x for x in mine.values()}.values()
                                                    if r["id"] not in seen and r["from"] != "string"] or ["none"]))
    print("\nNOTES\n  " + "\n  ".join(notes))


if __name__ == "__main__":
    main(*sys.argv[1:3])
