"""Measures `within` for the clean hits in a character's mechanics file (`clean_hits`), in the engine's metres.

    python 07_test/tools/measure_clean_hits.py [mechanics.json]

The wiki gives two ranges per move: how far it reaches and up to where it is a clean hit. The script lets the dummy walk away for a while, does the move
and looks how far it reaches here. The clean hit ends at the same share of that reach as on the wiki. Printed: the distance on the frame before the move hits,
which is where the built move decides. Put it into `within`. Needs FightingEngine and the built Paul and TekkenDummy.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M

STEPS = range(0, 100, 8)                                   # frames the dummy walks away before the move


def measure(rows):
    tests = {"%s %d" % (k, n): "n:%d %s n:40 | b:%d n:60" % (n + 8, r["input"], max(n, 1)) for k, r in rows.items() for n in STEPS}
    out = {}
    for name, c in M.run(tests, 0.5, p2=M.opponent("dummy")).items():
        state, n = name.rsplit(" ", 1)
        f = [t["fighters"] for t in c["trace"]]
        gap = lambda i: math.dist(*[x["position"][::2] for x in f[i]])                 # the engine's distance: from position to position
        own = [i for i, x in enumerate(f) if x[0]["state"] in (state, state + "_far")]
        if own:
            start = own[0] - 6                              # before the motion or the step into the move
            hit = min(x[1]["health"] for x in f) < f[0][1]["health"]
            out.setdefault(state, []).append((gap(start), gap(min(own[0] + rows[state]["active"] - 2, len(f) - 1)), hit))
    return out


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(M.STAGE), "06_mechanics", "mechanics_paul.json")
    rows = {k: v for k, v in json.load(open(path, encoding="utf-8"))["clean_hits"].items() if not k.startswith("_") and v.get("input")}
    for state, seen in measure(rows).items():
        far, near = rows[state]["range"]
        hits = [x for x in seen if x[2]]
        if not hits:
            print("%-16s never hit" % state)
            continue
        reach = max(x[0] for x in hits)
        last = min(seen, key=lambda x: abs(x[0] - (reach * near / far)))
        print("%-16s reaches %.2f m (wiki %.2f); clean up to %.2f m, then %.2f m apart just before the hit; now within = %s"
              % (state, reach, far, reach * near / far, last[1], rows[state].get("within")))
