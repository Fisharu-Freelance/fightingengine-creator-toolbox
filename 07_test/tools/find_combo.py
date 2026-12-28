"""Find the timing of combos in the simulator: does a combo from a guide connect with our build, and if not, which step drops?
    python find_combo.py ../../characters/paul/combos.json [part of a name]

The file holds "p1" (project; default Paul), "moves" {short name: inputs}, "combos" {name: [moves...]} and optional "p2" {name: inputs of
the opponent} (for counter hits), "starts" {name: [inputs, frame the user can act again]} for combos that don't start with a hit (low parry), "gap" (metres, default 0.4), "hits" (move -> number of hits it must land, default 1: set it for strings), "delays" (default DELAYS; negative ones for cancels, which start before the user can act). An input is what simulate.py takes ("df+2:3"); a move may contain waits.
Every step is tried at the first frame its user can act and then later ones (DELAYS). Found timings are written to combos_found.json next to
the file: inputs ready for regression.py, hits, damage and the way the opponent travelled. About 5 s per combo and step.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M

DELAYS = (0, 8, 16)                                # frames after the first possible one
BUFFER = 3                                         # the button is pressed that long before the character can act
TAIL = "n:75"


def length(tokens):
    return sum(int(t.split(":")[1]) for t in tokens.split() if ":" in t)


def before_button(move):
    """Frames of the move's inputs before its first button."""
    n = 0
    for t in move.split():
        if re.search(r"(^|\+)[1-4]", t.split(":")[0]):
            return n
        n += int(t.split(":")[1])
    return n


def look(r, start, total, opener):
    """(number of hits, damage, first frame the attacker can act again after `start`, dropped?, metres travelled). opener: hits of step 1"""
    f = [t["fighters"] for t in r["trace"]]
    lead = len(f) - total                          # frames before the first input
    hp = [b["health"] for a, b in f]
    hits = [i for i in range(1, len(hp)) if hp[i] < hp[i - 1]]
    busy = lambda s: s.split("::")[-1].startswith(("p_", "nj_", "tk_", "a_", "b_"))          # a_, b_: Bloody Roar fighters, human and beast
    i = start + lead
    while i < len(f) and not busy(f[i][0]["state"]):
        i += 1
    while i < len(f) and busy(f[i][0]["state"]):
        i += 1
    dropped = False
    for i0, i1 in list(zip(hits, hits[1:]))[opener - 1:]:
        dropped |= any(re.search(r"down|idle|movement|wake|guard", x[1]["state"].split("::")[-1]) for x in f[i0 + 2:i1])       # the hit itself still shows the old state
    p = [x[1].get("position") or [0, 0, 0] for x in f]
    return len(hits), round(hp[0] - hp[-1], 1), i - lead, dropped, round(max(abs(a - b) for a, b in zip(p[0], p[-1])), 1)


def find(conf, only=""):
    todo = {n: {"steps": list(s), "in": conf.get("starts", {}).get(n, ["n:14", 14])[0], "hits": 0, "free": conf.get("starts", {}).get(n, ["n:14", 14])[1], "log": [], "opener": 0} for n, s in conf["combos"].items() if only in n}
    done, d2 = {}, M.opponent("dummy")
    p1 = {"p1": os.path.join(M.FE, "Projects", conf["p1"], "character.fedef")} if conf.get("p1") else {}
    while todo:
        won = {}
        for delay in conf.get("delays", DELAYS):
            tests, at = {}, {}
            for n, c in todo.items():
                if n in won:
                    continue
                move = conf["moves"][c["steps"][0]]
                wait = max(1, c["free"] + delay - BUFFER - before_button(move) - length(c["in"])) if c["hits"] or c["log"] or n in conf.get("starts", {}) else 1
                first = "%s n:%d" % (c["in"], wait)
                at[n] = (first + " " + move, length(first) + before_button(move))
                tests[n] = "%s %s" % (at[n][0], TAIL) + (" | " + conf["p2"][n] if n in conf.get("p2", {}) else "")
            if not tests:
                break
            for n, r in M.run(tests, conf.get("gap", 0.4), p2=d2, jobs=2, **p1).items():
                hits, damage, free, dropped, way = look(r, at[n][1], length(at[n][0] + " " + TAIL), max(1, todo[n]["opener"]))
                if hits >= todo[n]["hits"] + conf.get("hits", {}).get(todo[n]["steps"][0], 1) and (not dropped or not todo[n]["log"]):      # an opener may hit twice before it launches
                    won[n] = dict(inputs=at[n][0], hits=hits, damage=damage, free=free, way=way, delay=delay)
        for n in list(todo):
            c = todo[n]
            if n not in won:
                done[n] = {"ok": False, "drops_at": c["steps"][0], "so_far": c["log"], "inputs": c["in"], "hits": c["hits"]}
                del todo[n]
            else:
                w = won[n]
                c["log"].append("%s +%d: %d hits, %.1f" % (c["steps"].pop(0), w["delay"], w["hits"], w["damage"]))
                c.update({"in": w["inputs"], "hits": w["hits"], "free": w["free"], "opener": c["opener"] or w["hits"]})
                if not c["steps"]:
                    done[n] = {"ok": True, "inputs": w["inputs"] + " " + TAIL, "hits": w["hits"], "damage": w["damage"], "travel": w["way"], "steps": c["log"]}
                    del todo[n]
            if n in done:
                print("OK  " if done[n]["ok"] else "DROP", n, "|", done[n].get("damage", ""), done[n].get("travel", ""), done[n].get("drops_at", ""), done[n].get("so_far", ""), flush=True)
    return done


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t0, path = time.time(), sys.argv[1]
    out = os.path.join(os.path.dirname(os.path.abspath(path)), "combos_found.json")
    old = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    old.update(find(json.load(open(path, encoding="utf-8")), sys.argv[2] if len(sys.argv) > 2 else ""))
    json.dump(old, open(out, "w", encoding="utf-8"), indent=1)
    print("%d of %d connect | %.0f s" % (sum(x["ok"] for x in old.values()), len(old), time.time() - t0))
