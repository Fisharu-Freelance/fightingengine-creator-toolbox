"""Plays every built fighter against every other and himself: jab, mid, low and throw, the opponent standing still or walking in.

    python 07_test/tools/pairings.py [Paul Alice Terry]     about 2 minutes, 3 engines at once

"ok" = damage or guard. A still opponent may guard by himself (Paul and Alice do), a walking one can't.
New fighter: add his four commands to MOVES (buttons as in simulate.py: 1 2 3 4).
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M  # noqa: E402

MOVES = {"Paul": {"jab": "1:3", "mid": "df+2:3", "low": "db+4:3", "throw": "1+3:3"},
         "Alice": {"jab": "1:3", "mid": "df+1:3", "low": "d+3:3", "throw": "f+4:3"},
         "Terry": {"jab": "1:3", "mid": "df+2:3", "low": "d+3:3", "throw": "f+2:3"}}


def path(trace, i):
    out = []
    for t in trace:
        s = t["fighters"][i]["state"].replace("borrowed:0::", "").replace("movement_set_", "")
        if not out or out[-1] != s:
            out.append(s)
    return " > ".join(out[:7])


def play(pair):
    a, b = pair
    sheet = [M.os.path.join(M.FE, "Projects", n, "character.fedef") for n in pair]
    tests = {}
    for k, v in MOVES[a].items():
        tests[k + ", still"] = "n:30 %s n:330 | n:370" % v
        tests[k + ", walking in"] = "n:30 %s n:330 | n:24 f:30 n:310" % v
    lines = []
    for k, c in M.run(tests, .42, p1=sheet[0], p2=sheet[1], jobs=1).items():
        tr = c["trace"]
        hp, victim = tr[-1]["fighters"][1]["health"], path(tr, 1)
        ok = hp < tr[0]["fighters"][1]["health"] or "guard" in victim and "walking" not in k
        lines.append("%s %s against %s, %s | health %.0f | %s | %s" % ("ok   " if ok else "CHECK", a, b, k, hp, path(tr, 0), victim))
    return lines


if __name__ == "__main__":
    names = sys.argv[1:] or list(MOVES)
    with ThreadPoolExecutor(3) as pool:
        lines = [x for part in pool.map(play, [(a, b) for a in names for b in names]) for x in part]
    print("\n".join(lines))
    bad = sum(x.startswith("CHECK") for x in lines)
    print("%d played, %d to check" % (len(lines), bad))
    sys.exit(bool(bad))
