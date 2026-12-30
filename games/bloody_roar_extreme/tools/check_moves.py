"""Plays every move and string of a built Bloody Roar fighter in the engine's simulator and says what comes out.

    python games/bloody_roar_extreme/tools/check_moves.py characters/alice/recipe.json [--hit 0.9] [--beast] [--only 144]

Without --hit: far from the opponent, does each input give its move? With --hit DISTANCE: how much damage, and what happens to the opponent?
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "07_test", "tools"), os.path.join(ROOT, "05_generate", "tools"), os.path.dirname(os.path.abspath(__file__))]
import simulate as M          # noqa: E402
import bre_system as S        # noqa: E402

KEY = {"1": "db", "2": "d", "3": "df", "4": "b", "6": "f", "7": "ub", "8": "u", "9": "uf"}
PRESS = {"P": "1", "B": "2", "K": "3", "G": "4"}
BEFORE = {"stand": "", "motion": "", "floor": "", "dash": "f:3 n:3 f:4", "run": "f:3 n:3 f:16", "lying": "d:4 n:3 d:30", "jump": "", "air": "u:14"}


def token(text):
    """'2 3 6 P' -> tokens for simulate.py; returns (tokens, frames before the button)"""
    text = "2 8 K" if text == "2 8K" else text
    if " " in text:
        p = text.split()
        return " ".join([KEY[x] + ":3" for x in p[:-2]] + ["%s+%s:3" % (KEY[p[-2]], PRESS[p[-1]])]), 3 * (len(p) - 2)
    d = "".join(KEY[c] for c in text if c.isdigit())
    return "+".join(([d] if d else []) + [PRESS[c] for c in text if c in PRESS]) + ":3", 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recipe")
    p.add_argument("--hit", type=float)
    p.add_argument("--beast", action="store_true")
    p.add_argument("--only")
    p.add_argument("--opponent", default="dummy")
    p.add_argument("--part", help="1/3 = the first third; run the parts side by side")
    a = p.parse_args()
    folder = os.path.dirname(os.path.join(ROOT, a.recipe))
    sheet = json.load(open(os.path.join(ROOT, a.recipe), encoding="utf-8"))["sheet"]
    s = S.System("", sheet, folder, {}, 1)
    kids = s.tree(a.beast)
    walk, places = s.names(kids, "b_" if a.beast else "a_")
    for i, r in sorted(s.moves.items()):
        if r["from"] and (a.beast or r["form"] != "beast"):
            walk((i,))
    tests, want = {}, {}
    for name, path in places.items():
        r = s.moves[path[0]]
        if r["from"] not in BEFORE or (a.only and not name.startswith(a.only)):
            continue
        tok, _ = token(r["input"].split(" | ")[0])
        line = " ".join(["n:20" + (" 2:3 n:60" if a.beast else ""), BEFORE[r["from"]], tok])
        for k in range(1, len(path)):
            inp, starts, until = next((i, st, u) for i, m, u, st in kids[path[:k]] if m == path[k])
            t, _ = token(inp)
            wait = max(2, min(until, starts) - 9)
            line += " n:%d %s" % (wait, t)
            if starts > wait + 6:
                line += " n:%d" % (starts - wait - 3)
        tests[name], want[name] = line + " n:70", name
    f = M.FE + "/Projects/%s/character.fedef" % sheet["project"]
    names, bad = list(tests), 0
    if a.part:
        i, k = (int(x) for x in a.part.split("/"))
        names = names[i - 1::k]
    for i in range(0, len(names), 60):
        part = {n: tests[n] for n in names[i:i + 60]}
        for n, r in M.run(part, a.hit or 6, p1=f, p2=M.opponent(a.opponent), jobs=2).items():
            one, two = M.summary(r, 0), M.summary(r, 1)
            ok = re.search(r"\b%s\[" % re.escape(n), one)
            bad += not ok
            if not ok or a.hit:
                hp = r["trace"][-1]["fighters"][1]["health"]
                print("%-4s %-9s %-22s dmg %-4g %s%s" % ("" if ok else "MISS", n, s.moves[places[n][-1]]["name"][:22], round(100 - hp, 1),
                                                          two[:150] if a.hit else one[-170:], "" if ok else "   <- " + tests[n]))
    print("%d moves, %d did not come out" % (len(tests), bad))


if __name__ == "__main__":
    main()
