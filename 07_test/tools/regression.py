"""Did an edit change anything it shouldn't have? Plays Paul's moves, both fighters' floor options and guards in the engine.

    python regression.py            compare with 07_test/baseline.txt and print every line that changed (about ten minutes)
    python regression.py --only "dummy tech"     only the tests with that in their name
    python regression.py --smoke paul            run Paul's curated fast regression subset
    python regression.py --smoke dummy           run Dummy's curated fast regression subset
    python regression.py --accept   store the last full run (last_run.txt) as the baseline without running it again; refused if Paul was rebuilt since
    python regression.py --save     store the current results as the new baseline, after checking the changes are intended

Before it starts it looks at memory, disk space, battery and other test engines, and stops if this PC is not up to it; during the run it waits when memory gets short.

Run it before a batch of edits (it should print "no changes"), after every rebuild, and --save once a change is right.
Lines hold states with frame counts and end health. Looks, sound and feel are not covered: those need the editor.
"""
import difflib
import json
import os
import re
import runpy
import sys
import time
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M  # noqa: E402

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAUL = os.path.join(M.FE, "Projects", "Paul", "character.fedef")
BASE = os.path.join(PIPE, "07_test", "baseline.txt")
LAST = os.path.join(PIPE, "07_test", "last_run.txt")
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


# Tekken inputs outside the plain move list: movement, jump attacks, held directions, full crouch, perfect and charged inputs
SPECIAL = {
    "d+1,4,2": "d+1:3 n:12 4:3 n:12 2:3 n:90",
    "walk f": "f:70 n:30",
    "walk b": "b:70 n:30",
    "run": "f:3 n:3 f:70 n:40",
    "jump u": "u:20 n:70",
    "jump uf hold": "uf:20 n:70",
    "jump uf tap": "uf:3 n:70",
    "jump ub tap": "ub:3 n:70",
    "uf4": "uf+4:3 n:80",
    "uf4 delayed": "uf:4 uf+4:3 n:80",
    "ub4": "ub+4:3 n:80",
    "ub3": "ub+3:3 n:80",
    "ub34": "ub+3+4:3 n:80",
    "uf3": "uf+3:3 n:80",
    "uf34": "uf+3+4:3 n:80",
    "air 1 early": "uf:9 n:1 1:3 n:80",
    "air 1 peak": "uf:18 n:1 1:3 n:80",
    "air 1 late": "uf:26 n:1 1:3 n:80",
    "air 2": "uf:15 n:1 2:3 n:80",
    "air 3": "uf:15 n:1 3:3 n:80",
    "air 4": "uf:28 n:1 4:3 n:80",
    "air back 4": "ub:15 n:1 4:3 n:80",
    "step u": "u:3 n:60",
    "step d": "d:3 n:60",
    "step u,3": "u:3 n:9 3:3 n:60",
    "df1~b": "df+1:3 b:40 n:20",
    "df1~b,2": "df+1:3 b:28 b+2:3 n:70",
    "32~b": "3:3 n:12 2:3 b:45 n:20",
    "32~b,3": "3:3 n:12 2:3 b:36 b+3:3 n:70",
    "ws12~b": "d:20 n:2 1:3 n:10 2:3 b:45 n:20",
    "ff22~b": "f:2 n:2 f+2:3 n:12 2:3 b:50 n:30",
    "ff21~b": "f:2 n:2 f+2:3 n:4 1:3 b:50 n:30",
    "qcf12~b": "d:2 df:2 f:2 f+1+2:3 b:50 n:30",
    "12~f": "1+2:3 f:50 n:30",
    "12~b": "1+2:3 b:50 n:30",
    "uf2~df": "uf+2:3 df:45 n:30",
    "f12~df": "f+1+2:3 df:45 n:30",
    "d1~d": "d+1:3 d:50 n:30",
    "FCdf4": "d:20 df:5 df+4:3 n:70",
    "dfhold4": "df:25 df+4:3 n:70",
    "FCdf2": "df:25 df+2:3 n:70",
    "FCdf2,2": "df:25 df+2:3 n:12 2:3 n:70",
    "FCdf2,1": "df:25 df+2:3 n:4 1:3 n:70",
    "df4 stand": "df+4:3 n:70",
    "FCd4": "d:25 d+4:3 n:60",
    "FCd3": "d:25 d+3:3 n:60",
    "ws4": "d:25 n:2 4:3 n:60",
    "ff21 early": "f:2 n:2 f+2:3 n:3 1:3 n:80",
    "ff21 perfect": "f:2 n:2 f+2:3 n:12 1:3 n:80",
    "demo regular": "d+4:3 n:12 2:3 n:9 1+2:3 n:90",
    "demo +16": "d+4:3 n:12 2:3 n:16 1+2:3 n:90",
    "demo +17": "d+4:3 n:12 2:3 n:17 1+2:3 n:90",
    "demo +21, too late": "d+4:3 n:12 2:3 n:21 1+2:3 n:90",
    "ub2": "ub+2:3 n:80",
    "ub2 held": "ub+2:40 n:80",
    "f12 held": "f+1+2:40 n:80",
    "heat smash": "2+3:3 n:100 2+3:3 n:150",
    "uf held, then 4": "uf:5 uf+4:3 n:80",
    "u, then d": "u:3 n:6 d:3 n:60",
    "d, then u": "d:3 n:10 u:3 n:60",
    "step d,1": "d:3 n:9 1:3 n:60",
    "ff21 late": "f:2 n:2 f+2:3 n:20 1:3 n:80",
    "dive, b": "df+3+4:3 df:20 b:40 n:20",
    "dive, rolled to b": "df+3+4:3 df:20 d:2 db:2 b:40 n:20",
    "uf tap then 4": "uf:3 n:2 4:3 n:80",
    "1+2 tap": "1+2:3 n:80",
    "1+2 held, f": "1+2:17 f+1+2:15 f:5 n:50",
    "1+2 held, b": "1+2:17 b+1+2:15 b:5 n:50",
    "demo +18": "d+4:3 n:12 2:3 n:18 1+2:3 n:90",
    "demo +19, perfect": "d+4:3 n:12 2:3 n:19 1+2:3 n:90",
    "demo +20, perfect": "d+4:3 n:12 2:3 n:20 1+2:3 n:90",
    "1+2 half charge": "1+2:32 n:80",
    "1+2 full charge": "1+2:75 n:80",
    "b2,1": "b+2:3 n:8 1:3 n:90",
    "b2,1 full charge": "b+2:3 n:8 1:60 n:90",
    "uf held, 4 later": "uf:12 uf+4:3 n:80",
    "f+1+2": "f+1+2:3 n:80",
}
# after a launch, against the opponent on the floor
GROUNDED = {
    "DPD.4": "df+3+4:3 df:18 df+4:3",
    "FC.df+4": "df:25 df+4:3",
    "f,F+2,2": "f:2 n:2 f+2:3 n:12 2:3",
    "b+4": "b+4:3",
    "d+4": "d+4:3",
    "f,F+4 far": "b:60 n:2 f:2 n:2 f+4:3",
    "db+1+2": "db+1+2:3",
    "db+2": "db+2:3",
    "db+3": "db+3:3",
    "db+4": "db+4:3",
    "qcf+3": "d:2 df:2 f:2 f+3:3",
    "qcb+3": "d:2 db:2 b:2 b+3:3",
    "d+2": "d+2:3",
    "d+1,4": "d+1:3 n:12 4:3",
    "ws3": "d:20 n:2 3:3",
    "2 misses": "2:3",
    "df+1 misses": "df+1:3",
}

# one bound per combo: a second one is refused, an opener that doesn't bound leaves it, a new combo has it again
BOUND = {
    "db+2 opener": "db+2:3 n:80",
    "launch, db+2": "df+2:3 n:40 db+2:3 n:90",
    "d+1+2, db+2 (refused)": "d+1+2:3 n:56 db+2:3 n:90",
    "again after getting up": "df+2:3 n:40 db+2:3 n:200 f:30 n:3 df+2:3 n:40 db+2:3 n:70 | n:170 u:30 n:300",
    "db+2 opener, then launch, db+2": "db+2:3 n:180 f:30 n:3 df+2:3 n:40 db+2:3 n:70 | n:85 u:40 n:300",
    # a dash up d+4,2,1+2 after the tornado: every hit connects
    "launch, db+2, dash, d+4,2,1+2": "f:12 df+2:3 n:40 db+2:3 n:52 f:2 n:2 f:8 n:1 d+4:3 n:12 2:3 n:19 1+2:3 n:100",
    "launch, b+1,2, dash, d+4,2,1+2": "f:12 df+2:3 n:40 b+1:3 n:12 2:3 n:50 f:2 n:2 f:8 n:1 d+4:3 n:12 2:3 n:19 1+2:3 n:100",
    "d+1+2, dash, d+4,2,1+2": "f:12 d+1+2:3 n:46 f:2 n:2 f:8 n:1 d+4:3 n:12 2:3 n:19 1+2:3 n:100",
}

# Strong Aerial Tailspin (DPD.1): own count next to the bound, two per combo, the third pushes far away. Still a high: misses crouchers
_DPD1 = "df+3+4:3 df:2 df+1:3 "
_TB = "f:12 df+2:3 n:40 db+2:3 n:72 " + _DPD1
TAILSPIN = {
    "bound, DPD.1, wr2": _TB + "n:54 f:2 n:2 f:2 n:2 f+2:3 n:80",
    "b+1,2, DPD.1": "f:12 df+2:3 n:32 b+1:3 n:12 2:3 n:62 " + _DPD1 + "n:80",
    "bound, DPD.1 x3": _TB + "n:54 " + _DPD1 + "n:54 " + _DPD1 + "n:100",
    "new combo has it again": _TB + "n:54 " + _DPD1 + "n:54 " + _DPD1 + "n:180 f:40 n:3 df+2:3 n:40 db+2:3 n:72 " + _DPD1 + "n:80 | n:400 u:40 n:400",
    "advanced combo (user)": "n:14 df+2:3 n:32 d:2 df:2 f:2 f+1:3 n:44 df+4:3 n:42 3:3 n:13 2:3 b:34 1+2:3 n:56 " + _DPD1 + "n:50 f:2 n:2 f:2 n:2 f+2:3 n:90",
    "relaunch x3": "n:14 df+2:3 n:32 " + "d:2 df:2 f:2 f+1:3 n:44 " * 3 + "n:60",
    "DPD.1 v crouch": _DPD1 + "n:60 | d:90",
    "DPD.1 v standing": "n:10 " + _DPD1 + "n:60",
}

# in the test cage, opponent's back to the wall (last two: carried there from the middle)
WALL = {
    "qcf+2": "d:2 df:2 f:2 f+2:3 n:180",
    "df+2, b+1,2": "n:14 df+2:3 n:27 f:6 n:2 f:4 b+1:3 n:12 2:3 n:120",
    "df+2, df+1, df+1, df+1": "n:14 df+2:3 n:27 f:6 n:2 f:4 df+1:3 n:40 f:4 df+1:3 n:38 f:4 df+1:3 n:120",
    "1,2 (no splat)": "n:14 1:3 n:8 2:3 n:120",
    "df+2, db+2, DPD.1": "n:14 df+2:3 n:40 db+2:3 n:72 df+3+4:3 df:2 df+1:3 n:120",
    "d+1+2 splats": "n:14 d+1+2:3 n:150",
    "d+1+2 splats, the bound is still there": "n:14 d+1+2:3 n:46 db+2:3 n:120",
    "qcf+2 blocked": "d:2 df:2 f:2 f+2:3 n:150 | b:220",
}
# Paul's tech (characters/paul/tech.md, from wavu.wiki/t/Paul_tech)
_Q = "d:2 df:2 f:2 "
_DIVE = "n:14 d:2 df:2 d:2 df:2 "
TECH_LIST = {
    "T1 df+1~b~u, Deathfist": "n:14 df+1:3 b:18 u:3 n:6 " + _Q + "f+2:3 n:90",
    "T1 3,2~b~u, Deathfist": "n:14 3:3 n:13 2:3 b:34 u:3 n:14 " + _Q + "f+2:3 n:90",
    "T1 ws1,2~b~u, Deathfist": "n:10 d:30 n:3 1:3 n:12 2:3 b:26 u:3 n:14 " + _Q + "f+2:3 n:90",
    "T3 2, wr2 buffered": "n:14 2:3 n:7 f:2 n:18 f:1 n:1 f:2 f+2:3 n:90",
    "T5 1+2~f~u": "n:14 1+2:20 f+1+2:3 u:3 n:30", "T5 1+2~b~u": "n:14 1+2:20 b+1+2:3 u:3 n:30",
    "T7 snake dash": "n:14 " + "d:2 df:2 d:2 df:2 u:2 n:8 " * 2 + "n:30",
    "T9 Deep Dive, ws1 at once": _DIVE + "n:1 1:3 n:80", "T9 Deep Dive, ws1 later": _DIVE + "n:10 1:3 n:80", "T9 Deep Dive .2": _DIVE + "df:1 df+2:3 n:80",
    "d, d/f held": "n:14 d:2 df:40 n:20", "d held, then d/f": "n:14 d:12 df:20 n:20",
}
# High and low crush (03_spec/tools/add_crush.py). The opponent's attack would land inside the frames; the last ones are the counter-checks
CRUSH = {
    "d/b+4 v jab": "n:14 db+4:3 n:60 | n:12 1:3 n:60", "d+2 v jab": "n:14 d+2:3 n:60 | n:12 1:3 n:60",
    "u/f+1 v jab": "n:14 uf+1:3 n:70 | n:19 1:3 n:60", "Deep Dive v jab": "n:14 d:2 df:2 d:2 df:2 n:50 | n:24 1:3 n:60",
    "u/f+4 v low": "n:14 uf+4:3 n:60 | n:10 d+4:3 n:60", "u/f+3 v low": "n:14 uf+3:3 n:60 | n:10 d+4:3 n:60",
    "f+4 v low": "n:14 f+4:3 n:60 | n:16 d+4:3 n:60", "u/f+2 v low": "n:14 uf+2:3 n:60 | n:16 d+4:3 n:60",
    "jump v low": "n:14 u:12 n:60 | n:16 d+4:3 n:60",
    "d/b+4 v mid": "n:14 db+4:3 n:60 | n:8 df+1:3 n:60", "u/f+4 v mid juggles": "n:14 uf+4:3 n:60 | n:11 df+1:3 n:60",
    "d/f+2 v jab": "n:14 df+2:3 n:60 | n:12 1:3 n:60", "d/f+2 v low": "n:14 df+2:3 n:60 | n:10 d+4:3 n:60",
}
RESPLAT = {                                        # in the test cage
    "1+2, qcf+1, qcf+3+4, d+1+2": "n:14 1+2:3 n:48 " + _Q + "f+1:3 n:38 " + _Q + "f+3+4:3 n:50 d+1+2:3 n:150",
    "only once per combo": "n:14 1+2:3 n:48 " + (_Q + "f+1:3 n:36 ") * 3 + "n:120",
}
# in the dojo (build_dojo.py): a breakable wall at 7, a railing at 9.8 with a drop behind it. "hard": the same stage with a hard
# wall (two hits), see hard_dojo(). name: (inputs, shift). The end position shows on which side of the wall the opponent is.
BREAK = {
    "1+2 breaks": ("n:14 1+2:3 n:150", 5.9),
    "f+3,2 breaks": ("n:14 f+3:3 n:15 2:3 n:120", 5.9),
    "df+1,1,2 breaks": ("n:14 df+1:3 n:12 1:3 n:12 2:3 n:120", 5.9),
    "qcf+2 starts Heat, then breaks": ("n:14 d:2 df:2 f:2 f+2:3 n:170 f:20 d:2 df:2 f:2 f+2:3 n:130", 5.9),
    "1+2 blocked": ("n:14 1+2:3 n:120 | b:200", 5.9),
    "df+2 only splats": ("n:14 df+2:3 n:150", 5.9),
    "4 on counter hit breaks": ("n:14 4:3 n:130 | n:14 df+2:3 n:130", 5.9),
    "4 only hits": ("n:14 4:3 n:130", 5.9),
    "db+2 (tornado) doesn't": ("n:14 db+2:3 n:130", 5.9),
    "on the wall doesn't": ("n:14 df+2:3 n:27 f:6 n:2 f:4 b+1+2:3 n:130", 5.9),
    "hard wall once": ("n:14 1+2:3 n:150", "hard"),
    "hard wall twice": ("n:14 1+2:3 n:170 f:30 n:5 1+2:3 n:130", "hard"),
    "railing, follow down": ("n:14 1+2:3 n:60 f:120 n:20", 8.7),
    "railing, no input": ("n:14 1+2:3 n:240", 8.7),
}


class _SuiteList(list):
    """Suites plus temporary stage JSON kept alive until the caller finishes using them."""
    def __init__(self):
        super().__init__()
        self._temp = tempfile.TemporaryDirectory(prefix="fe_dojo_")
        self.fallback = not os.path.isfile(M.DOJO)

    def stage_paths(self):
        if self.fallback:
            builder = os.path.join(PIPE, "04_blender", "tools", "build_dojo.py")
            j = {"arena": {}}
            runpy.run_path(builder)["rules"](j)
            normal = os.path.join(self._temp.name, "dojo.json")
            with open(normal, "w", encoding="utf-8") as target:
                json.dump(j, target)
        else:
            normal = M.DOJO
            with open(M.DOJO, encoding="utf-8") as source:
                j = json.load(source)
            required = ["arena", "hazards", "motions"]
            if not all(key in j for key in required):
                raise ValueError("Dojo stage lacks simulator-required rules: " + ", ".join(k for k in required if k not in j))
        hard = json.loads(json.dumps(j))
        hard["arena"]["wall_durability"][0] = 200
        hard_path = os.path.join(self._temp.name, "hard.json")
        with open(hard_path, "w", encoding="utf-8") as target:
            json.dump(hard, target)
        return normal, hard_path

    def close(self):
        if self._temp is not None:
            self._temp.cleanup()
            self._temp = None

    def __del__(self):
        self.close()


# Paul against Paul: what he blocks in each stance (high and mid when idle or walking back, low when crouching, nothing else)
GUARD = {"%s v %s" % (a, d): "n:14 %s:3 n:70 | %s" % (a, x) for a in ("1", "df+1", "d+4", "1+3")
         for d, x in {"idle": "n:90", "back": "b:90", "forward": "f:90", "crouch": "d:90"}.items()}
GUARD["1,2 v idle, then crouch"] = "n:14 1:3 n:8 2:3 n:80 | n:30 d:80"
# defence rules (tekken_defence.py, tekken_damage.py): the opponent's attack lands at frame 40
_IN = {"jab": ("1:3", 10), "mid": ("df+1:3", 13), "low": ("d+4:3", 16), "throw": ("1+3:3", 12)}
_AT = lambda k: "n:%d %s n:90" % (40 - _IN[k][1], _IN[k][0])
DEFENCE = {"armour %s v %s" % (m, k): "n:28 %s:3 n:80 | %s" % (m, _AT(k)) for m in ("b+1+2", "db+1+2") for k in _IN}
DEFENCE.update({"armour not yet v jab": "n:37 b+1+2:3 n:80 | " + _AT("jab"), "crouch v throw": "d:60 n:60 | " + _AT("throw"),
                "throw v crouch": "n:28 1+3:3 n:80 | d:90", "crouch v low": "d:60 n:60 | " + _AT("low"),
                "parry, combo": "n:42 df:10 n:25 f:2 n:2 f:8 n:1 d+4:3 n:12 2:3 n:19 1+2:3 n:60 | n:34 d+4:3 n:200",
                "counter hit": "n:22 d+4:3 n:50 | n:27 4:3 n:60"})
_WR2 = "n:14 f:2 n:2 f:2 n:2 f+2:3 "                          # running 2 on counter hit: tornado instead of the grab
DEFENCE.update({"counter wr2, qcf+2": _WR2 + "n:42 f:6 d:2 df:2 f:2 f+2:3 n:90 | n:26 4:3 n:300", "counter wr2, dash, d+1+2": _WR2 + "n:40 f:2 n:2 f:22 d+1+2:3 n:90 | n:26 4:3 n:300",
                "1+2 full v guard": "n:14 1+2:75 n:120 | n:60 b:200", "1+2 full v sidestep": "n:14 1+2:75 n:60 | n:62 u:3 n:300", "burst v jab": "n:14 2+3:3 n:100 | n:14 1:3 n:200"})
DEFENCE.update({"parry %d before v %s" % (n, k): "n:%d df:40 n:60 | %s" % (40 - n, _AT(k)) for n, k in ((4, "low"), (15, "low"), (25, "low"), (4, "mid"))})
DEFENCE.update({"break %s with %s" % (t, b): "n:20 %s n:80 | n:%d %s:3 n:90" % (x, w, b)
                for t, x, w in (("1+3", "1+3:3", 38), ("2+4", "2+4:3", 38), ("uf+1+2", "uf+1+2:3", 38), ("b+1+4", "b+1+4:3", 37)) for b in ("1", "2", "1+2")})
DEFENCE.update({"break 1+3 too late": "n:20 1+3:3 n:80 | n:60 1:3 n:90", "break the dummy's 1+3": "n:38 1:3 n:90 | n:20 1+3:3 n:90"})
# tekken_defence.py: 14 frames to break on a counter hit, 1 or 2 for normal throws, both for command throws, armour can't break, d/f from a crouch parries 10 frames. Paul v Paul
THROWS = {k: "n:20 1+3:3 n:60 | " + v for k, v in {
    "break at 19": "n:51 1:3 n:60", "break at 22": "n:54 1:3 n:60", "3 then 1": "n:38 3:2 n:4 1:3 n:60",
    "counter, break at 13": "n:24 df+2:2 n:19 1:3 n:60", "counter, break at 16": "n:24 df+2:2 n:22 1:3 n:60",
    "armour b+1+2": "n:14 b+1+2:2 n:22 1:3 n:60", "armour db+1+2": "n:17 db+1+2:2 n:19 1:3 n:60"}.items()}
THROWS.update({"1+2 a frame apart": "n:20 uf+1+2:3 n:60 | n:38 1:1 1+2:3 n:60", "1+2, 3 first": "n:20 uf+1+2:3 n:60 | n:38 3:2 n:4 1+2:3 n:60",
               "crouch parry 4 before": "n:10 d:35 df:30 n:60 | n:34 d+4:3 n:80", "crouch parry 12 before": "n:10 d:26 df:30 n:60 | n:34 d+4:3 n:80"})
# special lows, guard in a backdash, moves that end crouching, early motions (tekken_defence.py, gen_fe.py add_motion_attacks). Paul v Paul
LEVELS = {"%s v %s" % (m, k): "n:30 %s:3 n:60 | %s" % (m, v) for m in ("db+1", "d+2") for k, v in {
    "stand": "n:90", "crouch": "d:100", "walking": "f:100", "crush": "n:28 b+1+2:3 n:60", "low parry": "n:36 df:30 n:60", "jump": "n:20 u:14 n:60"}.items()}
LEVELS.update({"backdash v jab": "n:14 b:2 n:2 b:3 n:60 | n:14 1:3 n:80", "backdash v low": "n:14 b:2 n:2 b:3 n:60 | n:10 d+4:3 n:80",
               "half crouch, 4": "n:14 d:7 n+4:3 n:40", "db+4, 4": "n:14 db+4:3 n:38 4:3 n:40", "db+4, 1 8 early": "n:14 db+4:3 n:34 1:3 n:40",
               "db+4, d held, 4": "n:14 db+4:3 n:20 d:36 n+4:3 n:40", "db+4, d+1": "n:14 db+4:3 d:36 d+1:3 n:40", "db+4, nothing": "n:14 db+4:3 n:80",
               "db+4, qcf+2 early": "n:14 db+4:3 n:33 d:2 df:2 f+2:3 n:40", "d+4, qcf+2 early": "n:14 d+4:3 n:51 d:2 df:2 f+2:3 n:40"})
# clean hits (tekken_defence.clean_hits): the same input near and far; a Heat Dash; what follows Demoman's low
_CLEAN = {"qcf+2": "d:2 df:2 f:2 f+2:3 n:110", "qcb+2": "d:2 db:2 b:3 2:3 n:110", "d+4": "d+4:3 n:80", "d+4,2,1+2": "d+4:3 n:12 2:3 n:19 1+2:3 n:90", "qcf+3": "d:2 df:2 f:2 f+3:3 n:100", "DPD.df+4": "df+3+4:3 df:18 df+4:3 n:80"}
CLEAN = {half: {"%s %s" % (k, way): "n:14 " + _CLEAN[k] for k in ks} for half, way, ks in
         ((0.5, "near", list(_CLEAN)), (0.68, "far", ["d+4", "d+4,2,1+2"]), (1.1, "far", ["qcf+3"]), (1.27, "far", ["qcf+2", "qcb+2"]))}
CLEAN[0.2] = {"DPD.df+4 near": "n:14 df:18 4:3 n:80"}
CLEAN[0.75] = {"DPD.df+4 far": "n:14 df:18 4:3 n:80"}
CLEAN[0.68].update({"d+4,2,1+2 far, blocked": _CLEAN["d+4,2,1+2"].join(["n:14 ", " | n:33 b:150"]), "d+4 far, punished": "n:14 d+4:3 n:80 | n:60 df+2:12 n:90", "d+4 far, counter": "n:14 d+4:3 n:80 | n:20 df+2:3 n:80"})
CLEAN[1.1].update({"qcf+3 far, counter": "n:14 d:2 df:2 f:2 f+3:3 n:100 | n:22 df+2:3 n:80"})
CLEAN[1.27].update({"qcf+2 far, Heat Dash": "2+3:3 n:150 n:30 b:30 n:5 d:2 df:2 f:2 f+2:3 f:30 n:110"})
# attacks out of a long run, jump tween (tekken_run.py)
_RUN = "n:14 f:3 n:3 f:%d "
RUNS = {"slide": _RUN % 38 + "f+4:3 n:80", "slide, run too short": _RUN % 22 + "f+4:3 n:80", "dive": _RUN % 38 + "f+1+2:3 n:90", "shoulder": _RUN % 170 + "n:80",
        "shoulder blocked": _RUN % 170 + "n:80 | n:60 b:200", "slide blocked": _RUN % 38 + "f+4:3 n:80 | n:60 db:200", "stomp": "f:95 n:3 1+2:3 n:78 f:3 n:3 f:90 n:60"}
TWEEN = {"uf+4": "n:14 uf+4:3 n:60", "uf, 4 after 3": "n:14 uf:3 uf+4:3 n:60", "uf, 4 after 6": "n:14 uf:6 uf+4:3 n:60", "uf, 3+4 after 5": "n:14 uf:5 uf+3+4:3 n:60",
         "uf, 1 after 5": "n:14 uf:5 uf+1:3 n:60"}
WALL_KICK = {"b,b,ub": "n:14 b:2 n:2 b:4 ub:4 n:90", "b,b only": "n:14 b:2 n:2 b:4 n:90"}
# Rage (tekken_heat.py): Paul walks into four Death Fists of the other Paul, then has Rage
_HURT = "d:2 df:2 f:2 f+2:3 n:141 "
RAGE = {"art v jab": "f:640 n:10 df+1+2:3 n:200 | " + _HURT * 4 + "n:58 1:3 n:200", "art": "f:640 n:10 df+1+2:3 n:200 | " + _HURT * 4 + "n:200",
        "chip in Rage": "f:740 n:300 | " + "1+2:3 n:147 " * 5 + "2+3:3 n:100 f:30 1:3 n:60"}
# throws against another game's fighter, who breaks them with its own buttons (`throw_break` in its recipe): Alice's P (1), K (3), P+K. Only if she is built
ALICE = os.path.join(M.FE, "Projects", "Alice", "character.fedef")
TERRY = ALICE.replace("Alice", "Terry")
BREAKS = {"%s v Alice %s" % (t, n): "n:20 %s:3 n:80 | n:%d %s:3 n:90" % (t, w, b) for t, w in (("1+3", 38), ("2+4", 38), ("uf+1+2", 38), ("b+1+4", 37))
          for n, b in (("P", "1"), ("K", "3"), ("P+K", "1+3"))}
# back takedown of the crouching 1+2: punches, arm lock and the dummy's way out of each stage
_TD = "d:30 d+1+2:3 n:45 "
_OUT = lambda n, b: " | n:%d %s:3 n:200" % (n, b)
TAKEDOWN = {"nothing": "d:30 d+1+2:3 n:200", "1": _TD + "1:3 n:150", "2,2": _TD + "2:3 n:40 2:3 n:140", "1,1,1,1": _TD + "1:3 n:40 1:3 n:16 1:3 n:14 1:3 n:120",
            "1,2,1,2": _TD + "1:3 n:40 2:3 n:16 1:3 n:14 2:3 n:120", "arm lock": _TD + "1+2:3 n:220",
            "escape": "d:30 d+1+2:3 n:240" + _OUT(62, "1+2"), "escape too late": "d:30 d+1+2:3 n:240" + _OUT(75, "1+2"), "escape, wrong button": "d:30 d+1+2:3 n:240" + _OUT(62, "1"),
            "1 escaped": _TD + "1:3 n:200" + _OUT(92, "2"), "1, wrong button": _TD + "1:3 n:200" + _OUT(92, "1"), "2 escaped": _TD + "2:3 n:200" + _OUT(92, "1"),
            "last punch escaped": _TD + "1:3 n:40 1:3 n:16 1:3 n:14 1:3 n:120" + _OUT(168, "2"), "arm lock escaped": _TD + "1+2:3 n:220" + _OUT(110, "1+2")}
# attack reversal, throws against a parry, kick-up
REVERSAL = {"b+1+3 v jab": "n:20 1:3 n:200 | n:22 b+1+3:3 n:60", "b+2+4 v df+1": "n:20 df+1:3 n:200 | n:22 b+2+4:3 n:60", "v d+4": "n:20 d+4:3 n:200 | n:20 b+1+3:3 n:60",
            "too early": "n:20 4:3 n:200 | n:2 b+1+3:3 n:60", "v throw, 1 pressed": "n:20 1+3:3 n:200 | n:24 b+1+3:3 n:8 " + "1:2 n:2 " * 8}
KICK_UP = {k + ", " + how: v + p2 for k, v in (("throw", "n:20 1+3:3 n:200 | "), ("df+2", "n:20 df+2:3 n:200 | ")) for how, p2 in (("f held", "f:220"), ("nothing", "f:36 n:184"), ("f tapped", "f:36 " + "n:3 f:3 " * 30))}
_UB = "n:20 df+2:3 n:35 "
AIR_BURST = {"df+2": _UB + "2+3:3 n:260", "df+2, then df+4": _UB + "2+3:3 n:100 df+4:3 n:160", "df+2,4, then df+4": _UB + "4:3 n:33 2+3:3 n:106 df+4:3 n:160"}
# Alice against Alice: getting out of flights and hits
_L = "n:20 b+3:3 n:%d %s n:120 | f:42 n:24 1:3 n:4 %s n:40"
_SPIN = "n:20 d:2 df:2 f+1:3 n:140 | f:42 n:24 "
ESCAPE = {"flight, 1": "n:20 b+3:3 n:140 | f:42 n:24 1:3 n:60", "flight, 1 too early": "n:20 b+3:3 n:140 | f:42 n:8 1:3 n:76", "flight, G back": "n:20 b+3:3 n:140 | f:42 n:24 b+4:3 n:60",
          "flight, burst": "n:20 b+3:3 n:140 | f:42 n:8 1+2+3+4:3 n:90", "air guard G": _L % (46, "u+1:3", "4:60"), "air guard back": _L % (54, "3:3", "b:60"), "no air guard": _L % (54, "3:3", "n:60"),
          "spin, 1": _SPIN + "1:3 n:12 1:3 n:60", "spin, burst": _SPIN + "1+2+3+4:3 n:60", "low hit, burst": "n:20 d+3:3 n:140 | n:36 1+2+3+4:3 n:90",
          "low hit": "n:20 d+3:3 n:140 | n:130"}
# Terry (KOF: Maximum Impact): chains with early buttons, hits on a lying opponent, the guide's combo (11 hits, 62 of 200 in the original), throws
_LOW = "f:46 f+3:3 n:9 d+3:3 n:13 d+4:3 "
KOF = {"guide combo": _LOW + "n:60 d+3:3 n:22 f+3:3 n:9 d+3:3 n:13 d+4:3 n:34 d:3 u+2:3 n:110", "low chain": _LOW + "n:60", "chain, early button": "n:60 f+3:3 n:3 2:3 n:60",
       "Rising Tackle HP": "f:46 d:3 u+2:3 n:90", "Rising Tackle LP": "f:46 d:3 u+1:3 n:90", "Burn Knuckle": "n:20 d:3 db:3 b:3 b+1:3 n:100", "Power Dunk": "n:20 f:2 d:2 df+4:3 n:130",
       "hit lying": "f:46 d+4:3 n:60 f:12 d+3:3 n:50", "throw HP": "f:46 f+2:3 n:150", "throw HK": "f:46 b+4:3 n:150", "throw HP broken": "f:46 f+2:3 n:150 | n:52 2:3 n:120",
       "throw HK broken": "f:46 f+4:3 n:150 | n:50 2:3 n:120", "throw HK, wrong button": "f:46 f+4:3 n:170 | n:50 4:2 n:120",
       # blocked at both heights, waves (one at a time), cancels, the run
       "LP blocked low": "f:46 1:3 n:60 | db:200", "Power Wave": "n:20 d:2 df:2 f+1:3 n:110", "Power Wave blocked low": "n:20 d:2 df:2 f+1:3 n:110 | db:200",
       "Round Wave blocked high": "f:40 d:2 df:2 f+2:3 n:110 | b:200", "Round Wave blocked low": "f:40 d:2 df:2 f+2:3 n:110 | db:200", "Power Wave, lying": "f:46 d+4:3 n:40 d:2 df:2 f+1:3 n:110",
       "Power Geyser without power": "f:40 d:2 db:2 b:2 db:2 f+1:3 n:100", "d+HP into Power Wave": "f:46 d+2:3 n:6 d:2 df:2 f+1:3 n:90",
       "run": "n:5 f:2 n:2 f:40 n:40", "run, HP": "n:5 f:2 n:2 f:14 2:3 n:60", "run, roll": "n:5 f:2 n:2 f:12 f+1+3:3 n:60"}
# Paul passes a sidestepping opponent and stands with his back to them (tekken_back_turned.py)
_BT = "n:31 d:2 df:2 f:2 f+2:3 n:%d %s | n:36 u:3 n:90"
TURNED = {k: _BT % (85, k + ":3 n:80") for k in ("1", "2", "3", "4", "d+1", "d+2", "d+3", "d+4", "uf+1", "uf+3", "uf+4", "1+3", "2+4", "f", "b", "df", "db")}
TURNED.update({"no input": _BT % (150, "n:1"), "d held": _BT % (85, "d:60")})
# Heat (tekken_heat.py): engagers, Heat Dash (f held after a Heat Burst), chip, Heat Smash, recoverable health
BURST = "2+3:3 n:150 "
ENGAGER = {"f+2": "f+2:3", "f+4": "f+4:3", "qcf+2": "d:2 df:2 f:2 f+2:3", "qcb+2": "d:2 db:2 b:3 2:3", "uf+2": "uf+2:3"}
HEAT = dict({"engager " + k: v + " n:140" for k, v in ENGAGER.items()}, **{"dash " + k: BURST + v + " f:30 n:140" for k, v in ENGAGER.items()})
HEAT.update({"tap, no dash f+4": BURST + "f+4:3 f:5 n:140", "dash f+4 blocked": BURST + "f+4:3 f:30 n:100 | b:400", "smash": BURST + "2+3:3 n:260", "smash blocked": BURST + "2+3:3 n:240 | db:400",
             "engager in a juggle": "f:12 df+2:3 n:36 f+4:3 n:140", "launch into Heat Dash": BURST + "f:12 df+2:3 n:36 f+4:3 f:30 n:140",
             "engager gives back health": "f:30 n:150 u:3 n:45 f:2 n:2 f:35 n:14 f+4:3 n:100 | n:14 df+2:3 n:40 df+1:3 n:280",
             "jab gives back health": "f:30 n:150 u:3 n:45 f:2 n:2 f:45 n:14 1:3 n:80 | n:14 df+2:3 n:40 df+1:3 n:280"})
# moves with a Heat version (`heat_moves`): b+2,1 held launches; blocked it breaks the guard and b+1,2 is guaranteed
HOT_IN = "n:14 2+3:3 n:100 f:14 n:3 "
HEAT.update({"hot b2,1 held": HOT_IN + "b+2:3 n:10 1:60 n:80", "hot b2,1 held blocked, b1,2": HOT_IN + "b+2:3 n:10 1:60 n:32 b+1:3 n:8 2:3 n:60 | n:130 b:200",
             "no Heat b2,1 held blocked, b1,2": "n:14 b+2:3 n:10 1:60 n:32 b+1:3 n:8 2:3 n:60 | n:14 b:200",
             "hot d+1,2": HOT_IN + "d+1:3 n:8 2:3 n:80", "hot d+1,2 held": HOT_IN + "d+1:3 n:8 2:50 n:80", "d+1,2 held": "n:14 d+1:3 n:8 2:50 n:80",
             "hot 1+2": HOT_IN + "1+2:3 n:80", "hot 1+2 half": HOT_IN + "1+2:40 n:80", "hot 1+2 full": HOT_IN + "1+2:75 n:80",
             "hot f+1+2 held": HOT_IN + "n:16 f+1+2:40 n:80", "hot qcf+2": HOT_IN + "d:2 df:2 f:2 f+2:3 n:80"})
# early input (tekken_input.py): 7 frames before the fighter can act comes out at once, 12 is too early
BUFFER = {"%s, %s %d early" % (k, m, e): pre % (n - 3 - e) + x + ":3 n:20" + opp
          for k, (pre, n, opp) in {"after a jab": ("1:3 n:%d ", 39, ""), "block": ("n:%d ", 51, " | n:20 1:3 n:60"), "hit": ("f:32 n:%d ", 22, " | n:20 1:3 n:60")}.items()
          for m, x in {"df+2": "df+2", "1+3": "1+3"}.items() for e in (7, 12)}
# sidesteps: move, frames from the first input to the hit; the step is 18, 14 or 10 frames old when the move connects
STEP = {"1": ("1:3", 10), "df+1": ("df+1:3", 13), "df+2": ("df+2:3", 15), "qcf+2": ("d:2 df:2 f:2 f+2:3", 19), "3": ("3:3", 15),
        "b+3": ("b+3:3", 14), "f+3": ("f+3:3", 16), "qcf+3": ("d:2 df:2 f:2 f+3:3", 20), "1+3": ("1+3:3", 12), "db+2": ("db+2:3", 19)}
STEPS = {"%s v step %s %d" % (m, side, n): "n:%d %s n:12 | n:%d %s:3 n:90" % (50 - i, x, 50 - n, key)
         for m, (x, i) in STEP.items() for side, key in (("left", "u"), ("right", "d")) for n in (18, 14, 10)}
# Scaling after a low parry (tekken_damage.py): the combos "LP ..." in combos.json, and that it ends with the combo
_LP = "n:42 df:10 "
LOWPARRY = {"then nothing, jab when he stands": _LP + "n:190 f:12 n:4 1:3 n:60 | n:34 d+4:3 n:113 u:40 n:200", "then df+2 when he stands, qcf+1": _LP + "n:190 f:12 n:4 df+2:3 n:32 d:2 df:2 f:2 f+1:3 n:90 | n:34 d+4:3 n:113 u:40 n:300",
            "parry a mid": _LP + "n:28 1:3 n:60 | n:34 " + "df+2:3 n:200"}
# Defence drills of the dummy (training_drills.py): H pressed that many times, then the answer
_H = lambda n: "H:2 n:2 " * n
DRILL = dict({"%d" % n: _H(n) + "n:300" for n in range(1, 10)}, **{
    "off again": _H(3) + "T:2 n:200", "one back": _H(4) + "Y:2 n:200", "3 parried": _H(3) + "n:70 df:20 n:80", "1 armour": _H(1) + "n:62 b+1+2:3 n:80",
    "3 armour": _H(3) + "n:70 b+1+2:3 n:80", "4 long": _H(4) + "n:900", "6 broken": _H(6) + "n:92 1:3 n:200", "6 up again": _H(6) + "n:290 u:3 n:300",
    "7 walking": _H(7) + "n:60 f:120 n:150", "8 punished": _H(8) + "n:136 df+2:3 n:120", "10 v 4": _H(10) + "n:20 4:3 n:90",
    "11 v f+4": _H(11) + "n:20 f+4:3 n:90", "11 v f+3": _H(11) + "n:20 f+3:3 n:90", "11 v uf+2": _H(11) + "n:20 uf+2:3 n:90",
    "12 v 1+3": _H(12) + "n:60 1+3:3 n:90", "12 off": _H(12) + "n:60 T:2 n:60"})
CARRY = {
    "df+2, db+2": "n:14 df+2:3 n:29 f:10 db+2:3 n:150",
    "df+2, b+1,2": "n:14 df+2:3 n:29 f:10 b+1:3 n:12 2:3 n:150",
}


def combos():
    """The combos of a guide that find_combo.py got to connect."""
    p = os.path.join(PIPE, "characters", "paul", "combos_found.json")
    with open(os.path.join(PIPE, "characters", "paul", "combos.json"), encoding="utf-8") as source:
        p2 = json.load(source).get("p2", {})        # what the opponent does, for counter hits
    with open(p, encoding="utf-8") as source:
        found = json.load(source)
    return {"paul combo " + k: v["inputs"] + (" | %s n:600" % p2[k] if k in p2 else "") for k, v in found.items() if v["ok"]}


# anti-airs against a real 2D jumper (anti_air.py): he jumps in with HP; answered in time, too late, an empty jump, a jump over to the other side
def anti_air(move):
    hit, empty = "n:46 uf:20 uf+2:3 n:90", "n:46 uf:20 n:90"
    return {"in time": "n:64 %s:3 n:120 | %s" % (move, hit), "late": "n:76 %s:3 n:120 | %s" % (move, hit), "empty jump": "n:64 %s:3 n:120 | %s" % (move, empty),
            "no answer": "n:160 | " + hit}


def suites():
    """(tests, half distance, opponent[, in the cage: shift towards the wall]). Launch = df+2; stage simulation covers JSON rules, not plugins."""
    launch = "df+2:3 n:250"
    paul, dummy, guard = {}, {}, {}
    for k, v in FLOOR.items():
        paul["paul floor " + k] = "f:15 n:81 %s n:150 | %s" % (v, launch)          # walking forward: he blocks when idle
        dummy["dummy floor " + k] = "%s | n:96 %s n:150" % (launch, v)
    for k, v in TECH.items():
        paul["paul tech " + k] = "f:15 n:70 %s n:150 | %s" % (v, launch)
        dummy["dummy tech " + k] = "%s | n:87 %s n:150" % (launch, v)
    face_down = "f:2 n:2 f:2 n:2 f+2:3 n:380"                        # running 2 leaves the dummy face down
    for k, v in {"3": "n:204 3:3", "4": "n:204 4:3", "u": "n:204 u:3", "tech u": "n:187 u:5", "tech f": "n:187 f:5"}.items():
        dummy["dummy face down " + k] = "%s | %s n:180" % (face_down, v)
    for k, v in STAND.items():
        dummy["dummy " + k] = "n:1 | %s n:110" % v
        dummy["dummy %s v walking" % k] = "f:60 n:60 | %s n:110" % v                  # idle Paul blocks
    for k, v in {"3": "3:3", "4": "4:3", "d+4": "d+4:3"}.items():
        guard["paul floor %s vs stand guard" % k] = "f:15 n:81 %s n:150 | df+2:3 n:%d b:60" % (v, 90 if k == "d+4" else 99)
        guard["paul floor %s vs crouch guard" % k] = "f:15 n:81 %s n:150 | df+2:3 n:55 db:200" % v
    with open(os.path.join(PIPE, "03_spec", "wavu_paul_notes.json"), encoding="utf-8") as source:
        wavu = json.load(source)["moves"]
    moves = {k: from_wavu(k) for k in wavu if wavu[k].get("hit")}
    special = {"paul special " + k: v for k, v in SPECIAL.items()}
    grounded = {"paul grounded " + k: "df+2:3 n:84 %s n:90" % v for k, v in GROUNDED.items()}
    grounded.update({"paul bound " + k: v for k, v in BOUND.items()})
    grounded.update({"paul tailspin " + k: v for k, v in TAILSPIN.items()})
    result = _SuiteList()
    try:
        dojo, hard = result.stage_paths()
    except Exception:
        result.close()
        raise
    result.extend([({"paul " + k: v for k, v in moves.items() if v}, 0.6, "fightman"), (special, 0.6, "fightman"),
            ({"paul tech list " + k: v for k, v in TECH_LIST.items()}, 0.4, "dummy"), ({"paul resplat " + k: v for k, v in RESPLAT.items()}, 0.4, "dummy", 2.7),
            ({"paul wall " + k: v for k, v in WALL.items()}, 0.5, "dummy", 2.7), *[({"paul break " + k: v for k, (v, y) in BREAK.items() if y == x}, 0.6, "dummy", 5.9 if x == "hard" else x, hard if x == "hard" else dojo)
              for x in (5.9, "hard", 8.7)], ({"paul carry " + k: v for k, v in CARRY.items()}, 0.5, "dummy", 1.1),
            (grounded, 0.4, "dummy"), (combos(), 0.4, "dummy"), ({"paul guard " + k: v for k, v in GUARD.items()}, 0.5, PAUL),
            ({"paul " + k: v for k, v in STEPS.items()}, 0.6, "dummy"),
            ({"paul crush " + k: v for k, v in CRUSH.items()}, 0.4, PAUL),
            ({"paul " + k: v for k, v in DEFENCE.items()}, 0.6, "dummy"),
            ({"paul heat " + k: v for k, v in HEAT.items()}, 0.5, "dummy"),
            ({"paul low parry " + k: v for k, v in LOWPARRY.items()}, 0.4, "dummy"),
            ({"dummy drill " + k: v for k, v in DRILL.items()}, 0.6, "dummy"),
            ({"paul level " + k: v for k, v in LEVELS.items()}, 0.5, PAUL),
            *[({"paul clean " + k: v for k, v in t.items()}, half, "dummy") for half, t in CLEAN.items()],
            ({"paul long run " + k: v for k, v in RUNS.items()}, 2.6, "dummy"), ({"paul tween " + k: v for k, v in TWEEN.items()}, 0.6, "dummy"),
            ({"paul off the wall " + k: v for k, v in WALL_KICK.items()}, 0.4, "dummy", -3.5),
            ({"paul rage " + k: v for k, v in RAGE.items()}, 0.5, PAUL),
            ({"paul throw rule " + k: v for k, v in THROWS.items()}, 0.6, PAUL),
            *([({"paul throw " + k: v for k, v in BREAKS.items()}, 0.4, ALICE)] if os.path.exists(ALICE) else []),
            ({"paul turned " + k: v for k, v in TURNED.items()}, 0.6, "dummy"),
            ({"paul buffer " + k: v for k, v in BUFFER.items()}, 0.5, "dummy"),
            ({"paul takedown " + k: v for k, v in TAKEDOWN.items()}, 0.5, "dummy"), ({"paul air burst " + k: v for k, v in AIR_BURST.items()}, 0.5, "dummy"),
            ({"paul reversal " + k: v for k, v in REVERSAL.items()}, 0.6, PAUL), ({"paul kick-up " + k: v for k, v in KICK_UP.items()}, 0.45, PAUL),
            *([({"alice escape " + k: v for k, v in ESCAPE.items()}, 0.6, (ALICE, ALICE))] if os.path.exists(ALICE) else []),
            (dict(paul, **dict(dummy, **guard)), 0.5, "dummy"),
            *([({"terry " + k: v for k, v in KOF.items()}, 0.5, (TERRY, "dummy"))] if os.path.exists(TERRY) else []),
            *([({"paul anti-air " + k: v for k, v in anti_air("df+2").items()}, 1.35, TERRY)] if os.path.exists(TERRY) else []),
            *([({"alice anti-air " + k: v for k, v in anti_air("f+1").items()}, 1.35, (ALICE, TERRY))] if os.path.exists(TERRY) and os.path.exists(ALICE) else [])])
    return result


def close_suites(items):
    """Release temporary Dojo JSON associated with an unconsumed suite list."""
    if isinstance(items, _SuiteList):
        items.close()


def own_lists():
    """characters/<name>/tests.txt: every built fighter with such a list is played against FightMan."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for c in sorted(os.listdir(os.path.join(root, "characters"))):
        f, r = (os.path.join(root, "characters", c, n) for n in ("tests.txt", "recipe.json"))
        if os.path.exists(f) and os.path.exists(r):
            with open(r, encoding="utf-8") as x:
                sheet = os.path.join(os.path.dirname(os.path.dirname(PAUL)), json.load(x)["sheet"]["project"], "character.fedef")
            with open(f, encoding="utf-8") as x:
                rows = [l.strip().partition(" = ") for l in x if " = " in l and not l.startswith("#")]
            if os.path.exists(sheet):
                yield {"%s %s" % (c, n): v for n, _, v in rows}, 0.6, (sheet, "fightman")


# A character suite longer than this must provide its own truncated smoke manifest
# of no more than len(PAUL_SMOKE) cases, covering the same behavior classes.
PAUL_SMOKE = (
    # Inputs and representative move paths.
    "paul floor 3", "paul floor d+4", "paul floor u,3", "paul special d+1,4,2",
    "paul special heat smash", "paul special jump uf hold", "paul special FCdf2,2",
    "paul tech list T1 df+1~b~u, Deathfist", "paul tech list T3 2, wr2 buffered",
    "paul buffer after a jab, df+2 7 early", "paul buffer block, 1+3 12 early",
    # Launch, grounded follow-ups, bound and tailspin.
    "paul grounded DPD.4", "paul grounded 2 misses", "paul bound launch, db+2",
    "paul bound d+1+2, db+2 (refused)", "paul tailspin bound, DPD.1, wr2",
    "paul tailspin DPD.1 v crouch", "paul carry df+2, db+2",
    # Walls and stage transitions.
    "paul wall qcf+2", "paul wall qcf+2 blocked", "paul wall d+1+2 splats",
    "paul resplat only once per combo", "paul break 1+2 breaks", "paul break qcf+2 starts Heat, then breaks",
    "paul break hard wall twice", "paul break railing, follow down",
    # Defence and hit-level behavior.
    "paul guard 1 v idle", "paul guard d+4 v crouch", "paul crush d/b+4 v jab",
    "paul crush u/f+4 v low", "paul armour b+1+2 v jab", "paul crouch v throw",
    "paul parry, combo", "paul level db+1 v low parry", "paul low parry then df+2 when he stands, qcf+1",
    # Movement and positional behavior.
    "paul clean qcf+2 near", "paul clean qcf+2 far", "paul clean qcf+2 far, Heat Dash", "paul clean DPD.df+4 near", "paul clean DPD.df+4 far",
    "paul long run slide", "paul long run slide, run too short", "paul tween uf, 4 after 3",
    "paul off the wall b,b,ub", "paul turned no input", "paul turned d held",
    # Throws, reversals, wake-up and special resources.
    "paul throw rule break at 19", "paul throw rule counter, break at 13",
    "paul takedown escape", "paul takedown escape too late", "paul reversal b+1+3 v jab",
    "paul kick-up throw, nothing", "paul air burst df+2,4, then df+4",
    "paul heat engager f+2", "paul heat dash qcf+2", "paul heat smash blocked",
    "paul rage chip in Rage",
)

DUMMY_SMOKE = (
    "dummy drill 1", "dummy drill 3 parried", "dummy drill 1 armour",
    "dummy drill 6 broken", "dummy drill 6 up again", "dummy drill 7 walking",
    "dummy drill 8 punished", "dummy drill 10 v 4", "dummy drill 11 v uf+2",
    "dummy drill 12 off", "dummy floor none", "dummy floor 3", "dummy floor u",
    "dummy floor u,3", "dummy floor f+3", "dummy floor b+4", "dummy floor hold d",
    "dummy tech u", "dummy tech f", "dummy tech b", "dummy face down 3",
    "dummy face down tech u", "dummy 1", "dummy 1 v walking", "dummy 1,2",
    "dummy 1,2,1 v walking", "dummy 1,2,4", "dummy 2 v walking", "dummy 3",
    "dummy 3 v walking", "dummy 4", "dummy 4 v walking", "dummy df+1",
    "dummy df+1 v walking", "dummy df+2", "dummy f+2 v walking", "dummy d+3",
    "dummy d+3 v walking", "dummy d+4", "dummy d+4 v walking", "dummy db+4",
    "dummy df+4 v walking", "dummy b+4", "dummy b+4 v walking", "dummy uf+4",
    "dummy uf+4 v walking", "dummy ws4", "dummy ws4 v walking", "dummy 1+3",
    "dummy 1+3 v walking", "dummy 2+4",
)


def paul_smoke_cases():
    """Stable, representative Paul cases for fast post-edit verification."""
    return list(PAUL_SMOKE)


def dummy_smoke_cases():
    """Stable, representative Dummy cases for fast post-edit verification."""
    return list(DUMMY_SMOKE)


def smoke_cases(character):
    manifests = {"paul": PAUL_SMOKE, "dummy": DUMMY_SMOKE}
    try:
        return list(manifests[character])
    except KeyError:
        raise ValueError("unknown smoke character: " + character) from None


def smoke_suites(character):
    """Return the smoke cases with the original opponent and stage metadata."""
    manifest = smoke_cases(character)
    catalog = {}
    all_suites = suites()
    try:
        for tests, half, who, *cage in all_suites:
            for name, inputs in tests.items():
                catalog[name] = ({name: inputs}, half, who, *cage)
        missing = [name for name in manifest if name not in catalog]
        if missing:
            raise KeyError(character.title() + " smoke cases missing from suites: " + ", ".join(missing))
        selected = [catalog[name] for name in manifest]
        if isinstance(all_suites, _SuiteList):
            all_suites.clear()
            all_suites.extend(selected)
            return all_suites
        return selected
    except Exception:
        if isinstance(all_suites, _SuiteList):
            all_suites.close()
        raise


def paul_smoke_suites():
    return smoke_suites("paul")


def dummy_smoke_suites():
    return smoke_suites("dummy")


def character_case_counts():
    """Count generated cases by character name for smoke-suite enforcement."""
    counts = {}
    all_suites = suites()
    try:
        for tests, *_ in all_suites:
            for name in tests:
                character = name.split(" ", 1)[0]
                counts[character] = counts.get(character, 0) + 1
    finally:
        if isinstance(all_suites, _SuiteList):
            all_suites.close()
    return counts


def smoke_manifest_gaps():
    """Return characters needing a smoke manifest under the Paul-size rule."""
    manifests = {"paul": paul_smoke_cases(), "dummy": dummy_smoke_cases()}
    limit = len(PAUL_SMOKE)
    return {
        character: count
        for character, count in character_case_counts().items()
        if count > limit and character not in manifests
    }


def report(only="", smoke=""):
    lines = []
    owned = None
    source = smoke_suites(smoke) if smoke else suites()
    if isinstance(source, _SuiteList):
        owned = source
    if owned and owned.fallback and (not only or any(term in only.lower() for term in ("wall", "break", "carry"))):
        print("WARNING: Dojo regression uses simulator-only arena/hazard/motion JSON; plugin wall visibility and sound are not tested.", flush=True)
    try:
        if not smoke:
            source = [*source, *own_lists()]
        todo = [({k: v for k, v in t.items() if only in k}, half, who, *cage) for t, half, who, *cage in source]
        todo = [x for x in todo if x[0]]
        with ThreadPoolExecutor(3) as ex:                               # three suites at once; simulate.py limits the engine processes to what fits in memory
            done = list(ex.map(lambda x: M.run(x[0], x[1], p2=M.opponent(x[2][1] if isinstance(x[2], tuple) else x[2]), **({"p1": x[2][0]} if isinstance(x[2], tuple) else {}), **({"stage": x[4] if x[4:] else M.CAGE, "shift": x[3]} if x[3:] else {})), todo))
    finally:
        if owned:
            owned.close()
    for cases in done:
        for name, c in cases.items():
            f = c["trace"][-1]["fighters"]
            if " break " in name and name.split(" break ")[1] in BREAK:
                name += " | P1 at %.1f, P2 at %.1f" % tuple(x["humanoid_points"]["pelvis"][0] for x in f)
            lines.append("%s | hp %d %d | P1 %s | P2 %s" % (name, round(f[0]["health"]), round(f[1]["health"]), M.summary(c, 0), M.summary(c, 1)))
    return lines


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    smoke = "--smoke" in sys.argv
    smoke_name = sys.argv[sys.argv.index("--smoke") + 1] if smoke and sys.argv.index("--smoke") + 1 < len(sys.argv) else ""
    if smoke and smoke_name not in ("paul", "dummy"):
        raise SystemExit("--smoke accepts only: paul or dummy")
    if smoke and only:
        raise SystemExit("--smoke cannot be combined with --only")
    stray = [x for x in sys.argv[1:] if x not in ("--only", "--smoke", "--save", "--accept", "--anyway") and x not in (only, smoke_name)]
    if stray:
        raise SystemExit("unknown: %s (part of the suite: --only TEXT)" % " ".join(stray))
    if "--accept" in sys.argv:
        if not os.path.exists(LAST) or os.path.getmtime(LAST) < os.path.getmtime(os.path.join(os.path.dirname(PAUL), "character.festate")):
            raise SystemExit("--accept: no full run since the last build")
        text = open(LAST, encoding="utf-8").read()
        open(BASE, "w", encoding="utf-8", newline="\n").write(text)
        print("accepted %d results" % len(text.splitlines()))
        raise SystemExit
    stop, note = M.preflight(full=not only and not smoke)
    print("\n".join("This PC: " + x for x in note), flush=True)
    if stop and "--anyway" not in sys.argv:
        raise SystemExit("Not started, to protect this PC:\n  " + "\n  ".join(stop) + "\nIf you are sure: the same command with --anyway (the memory is still watched during the run).")
    began = time.time()
    now = report(only, smoke=smoke_name if smoke else "")
    if not only and not smoke:
        M.save_settings(dict(M.settings(), full_seconds=round(time.time() - began), full_engines=M.LIMIT))       # for: pipeline system
        open(LAST, "w", encoding="utf-8", newline="\n").write("\n".join(now) + "\n")
    if "--save" in sys.argv:
        if only or smoke:
            raise SystemExit("--save needs the full run")
        open(BASE, "w", encoding="utf-8", newline="\n").write("\n".join(now) + "\n")
        print("saved %d results" % len(now))
        raise SystemExit
    old = open(BASE, encoding="utf-8").read().splitlines()
    if smoke:
        smoke_names = set(smoke_cases(smoke_name))
        old = [x for x in old if x.split(" | ")[0] in smoke_names]
        # The manifest is deliberately grouped by behavior, while BASE keeps
        # the full-suite order. Compare smoke results by case name so a
        # subset run does not report a false diff solely because of ordering.
        old.sort()
        now.sort()
    else:
        old = [x for x in old if only in x.split(" | ")[0]]
    diff = [x for x in difflib.unified_diff(old, now, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    print("\n".join(diff) if diff else "no changes in %d results" % len(now))
    raise SystemExit(1 if diff else 0)
