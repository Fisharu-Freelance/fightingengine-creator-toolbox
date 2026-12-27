"""Did an edit change anything it shouldn't have? Plays Paul's moves, both fighters' floor options and guards in the engine.

    python regression.py            compare with 07_test/baseline.txt and print every line that changed (under two minutes)
    python regression.py --only "dummy tech"     only the tests with that in their name
    python regression.py --save     store the current results as the new baseline, after checking the changes are intended

Run it before a batch of edits (it should print "no changes"), after every rebuild, and --save once a change is right.
Lines hold states with frame counts and end health. Looks, sound and feel are not covered: those need the editor.
"""
import difflib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M  # noqa: E402

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(PIPE, "07_test", "baseline.txt")
STANCE = {"CS": "d:2 df:2 f:2 ", "SWA": "d:2 db:2 b:3 ", "SS": "u:3 n:9 "}
SKIP = r"[HR]\.|FC|hFC|OTG|Take|Left|Right|Back|db\+4|1\+2\+3|qcf|cd|d,db"


def from_wavu(move, gap=13):
    """Wavu notation -> simulate.py inputs, None for moves this can't type (Heat, Rage, throws from odd sides ...)."""
    s, pre = move, ""
    m = re.match(r"(CS|SWA|SS)\.(.*)", s)
    if m:
        pre, s = STANCE[m[1]], ("f+" if m[1] == "CS" else "") + m[2]
    elif s.startswith("DPD.df+"):
        pre, s = "df+3+4:3 n:18 ", s[7:]
    elif s.startswith("ws"):
        pre, s = "d:20 n:2 ", s[2:]
    elif re.match(SKIP, s) or ":" in s or "~" in s or "*" in s:
        return None
    out, parts = [], s.split(",")
    for i, p in enumerate(parts):
        if p in ("f", "uf") and i + 1 < len(parts):
            out += [p + ":2", "n:2" if p == "f" else "n:14"]
        elif p != "n":
            p = p.replace("F+", "f+")
            if not re.search(r"\d", p) or re.search("[A-Z]", p):
                return None
            out += [p + ":3", "n:%d" % gap]
    text = pre + " ".join(out) + " n:75"
    try:
        M.phases(text)
    except KeyError:
        return None
    return text


FLOOR = {"none": "n:9", "3": "3:3", "4": "4:3", "d+4": "d+4:3", "u": "u:3", "u,3": "u:2 n:5 3:3", "u,4": "u:2 n:5 4:3", "f+3": "f+3:3",
         "f+4": "f+4:3", "b+3": "b+3:3", "b+4": "b+4:3", "f+1+2": "f+1+2:3", "3+4": "3+4:3", "hold d": "d:60", "1": "1:3", "d+1": "d+1:3",
         "f": "f:3", "b": "b:3"}
TECH = {"u": "u:4", "f": "f:4", "b": "b:4", "1": "1:3", "2": "2:3", "3": "3:3", "4": "4:3"}
STAND = {"1": "1:3", "1,2": "1:3 n:9 2:3", "1,2,1": "1:3 n:9 2:3 n:9 1:3", "1,2,4": "1:3 n:9 2:3 n:9 4:3", "2": "2:3", "3": "3:3", "4": "4:3",
         "df+1": "df+1:3", "df+2": "df+2:3", "f+2": "f+2:3", "d+3": "d+3:3", "d+4": "d+4:3", "db+4": "db+4:3", "df+4": "df+4:3", "b+4": "b+4:3",
         "uf+4": "uf+4:3", "ws4": "d:30 n:2 4:3", "1+3": "1+3:3", "2+4": "2+4:3"}


def suites():
    """name: (tests, half distance, opponent). Launch = df+2; the launched fighter lands 84 frames after the first input."""
    launch = "df+2:3 n:250"
    paul, dummy, guard = {}, {}, {}
    for k, v in FLOOR.items():
        paul["paul floor " + k] = "n:96 %s n:150 | %s" % (v, launch)
        dummy["dummy floor " + k] = "%s | n:96 %s n:150" % (launch, v)
    for k, v in TECH.items():
        paul["paul tech " + k] = "n:85 %s n:150 | %s" % (v, launch)
        dummy["dummy tech " + k] = "%s | n:85 %s n:150" % (launch, v)
    face_down = "f:2 n:2 f:2 n:2 f+2:3 n:380"                        # running 2 leaves the dummy face down
    for k, v in {"3": "n:204 3:3", "4": "n:204 4:3", "u": "n:204 u:3", "tech u": "n:187 u:5", "tech f": "n:187 f:5"}.items():
        dummy["dummy face down " + k] = "%s | %s n:180" % (face_down, v)
    for k, v in STAND.items():
        dummy["dummy " + k] = "n:1 | %s n:110" % v
    for k, v in {"3": "3:3", "4": "4:3", "d+4": "d+4:3"}.items():
        guard["paul floor %s vs stand guard" % k] = "n:96 %s n:150 | df+2:3 n:%d b:60" % (v, 90 if k == "d+4" else 99)
        guard["paul floor %s vs crouch guard" % k] = "n:96 %s n:150 | df+2:3 n:55 db:200" % v
    wavu = json.load(open(os.path.join(PIPE, "03_spec", "wavu_paul_notes.json"), encoding="utf-8"))["moves"]
    moves = {k: from_wavu(k) for k in wavu if wavu[k].get("hit")}
    return [({"paul " + k: v for k, v in moves.items() if v}, 0.6, "fightman"),
            (dict(paul, **dict(dummy, **guard)), 0.5, "dummy")]


def report(only=""):
    lines = []
    todo = [({k: v for k, v in t.items() if only in k}, half, who) for t, half, who in suites()]
    todo = [x for x in todo if x[0]]
    with ThreadPoolExecutor(2) as ex:                               # both suites at once, 4 engine processes each
        done = list(ex.map(lambda x: M.run(x[0], x[1], p2=M.opponent(x[2])), todo))
    for cases in done:
        for name, c in cases.items():
            f = c["trace"][-1]["fighters"]
            lines.append("%s | hp %d %d | P1 %s | P2 %s" % (name, round(f[0]["health"]), round(f[1]["health"]), M.summary(c, 0), M.summary(c, 1)))
    return lines


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    now = report(only)
    if "--save" in sys.argv:
        if only:
            raise SystemExit("--save needs the full run")
        open(BASE, "w", encoding="utf-8", newline="\n").write("\n".join(now) + "\n")
        print("saved %d results" % len(now))
        raise SystemExit
    old = open(BASE, encoding="utf-8").read().splitlines()
    old = [x for x in old if only in x.split(" | ")[0]]
    diff = [x for x in difflib.unified_diff(old, now, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    print("\n".join(diff) if diff else "no changes in %d results" % len(now))
    raise SystemExit(1 if diff else 0)
