"""Wall splats: an opponent knocked into a wall hangs on it, slides down and ends up lying (Tekken 8: wDm_AirF_00).

The attack side is one setting per move (wall_impact = auto, see state_text() in gen_fe.py): knockbacks, launches and hits
on an airborne opponent splat, ordinary standing hits don't. The Fairness System allows `wall_splats` per combo (2, the second only with `resplat` moves) and scales the damage
after it (06-combo). Hits on the splatted opponent run through WALL_ROUTES (gen_fe.py): two more stay on the wall, the third drops them.
All of these states are lent to the opponent, so they must not lead to a state with attack branches ("Outgoing wall graph
must be passive"): they end in tk_wall_down (tekken_floor.py).
The clip comes from the user's own export: 02_normalize/tools/export_named.py ... 02_normalize/anim_floor ... wDm_AirF_00.
"""
import copy
import json
import os

import gen_fe as G
import tekken_floor as F

SOURCE = "wDm_AirF_00"
UNIT = 0.0104                                      # metres per clip unit
OUT = 0.55                                         # metres the body slides away from the wall as it lies back
BACK = 0.12                                        # metres the body is moved towards the wall, so the back touches it
# (frame, metres the body's reference point is above the floor); the game moves this by code
SLIDE = [(0, 1.02), (24, 1.00), (34, 0.80), (44, 0.50), (54, 0.28), (66, 0.18), (82, 0.10), (99, 0.10)]
# state: (label, first clip frame, last clip frame, highest start: each hit catches them lower)
STATES = {
    "tk_wall_splat": ("Wall splat", 0, 60, 2.0),
    "tk_wall_hit": ("Hit on the wall (1st)", 8, 60, 0.80),
    "tk_wall_hit2": ("Hit on the wall (2nd)", 28, 60, 0.66),
    "tk_wall_drop": ("Falls off the wall", 34, 60, 0.45),
    "tk_wall_slump": ("Slides down the wall", 60, 84, 2.0),      # on the floor from here on
}
DOWN = 36                                          # frames lying after that; then the engine makes them get up
KEYS = {n: n for n in STATES if n in ("tk_wall_hit", "tk_wall_hit2", "tk_wall_drop")}


def _height(f):
    for (a, x), (b, y) in zip(SLIDE, SLIDE[1:]):
        if f <= b:
            return x + (y - x) * (f - a) / (b - a)
    return SLIDE[-1][1]


def clips(files):
    """One clip per state, cut from the game's and given its height."""
    src = json.load(open(files[SOURCE]))
    out = []
    for name, (_, a, b, top) in STATES.items():
        n = b - a + 1
        c = dict(src, name=name, frames=n - 1, tracks={})
        for bone, t in src["tracks"].items():
            c["tracks"][bone] = {k: ([v[min(i, len(v) - 1)] for i in range(a, b + 1)] if isinstance(v, list) else v) for k, v in t.items()}
        c["tracks"]["Trans"] = dict(c["tracks"]["Trans"], p=[
            [0, -min(top, _height(a + i)) / UNIT, -BACK * (1 - i / (n - 1) if name == "tk_wall_slump" else 1) / UNIT] for i in range(n)])
        out.append(copy.deepcopy(c))
    return out


def add(folder):
    """States, reaction keys and the engine's wall rule. The clips must already be in fighter.json."""
    labels = {}
    for name, (label, a, b, _) in STATES.items():
        n = b - a
        text = G.HEADER_STATE + ("; Reaction keys: \"%s\"\n" % name if name in KEYS else "") + "[State %s]\n; %s (Tekken 8: %s)\n" % (name, label, SOURCE)
        slump = name == "tk_wall_slump"
        text += "frames = %d\nnext = %s\nfree = false\n" % (n, "tk_wall_down" if slump else "tk_wall_slump")
        # The splat is airborne by body mark only: with stance = airborne the engine adds the rest of the juggle's flight to
        # the clip's height. The hit states need the stance (juggle scaling); their routes stop the flight instead.
        text += "stance = lying\n" if slump else "stance = airborne\n" if name in KEYS else 'body_marks = [{"frames":[1,%d],"airborne":true}]\n' % n
        text += "push = true\nfloor_support = true\nhurtable = true\nmovement_fallback = stay\n"
        if name in ("tk_wall_splat", "tk_wall_slump"):
            text += "\n[Event 1]\nframe = 0\nclock = state\nsound = ground:fall\n"
        for i, (a, b, v) in enumerate([(1, n, OUT / n)] if slump else [(1, 8, -0.03), (9, n, 0)], 1):     # to the wall / away from it
            text += "\n[Travel %d]\nstart = %d\nend = %d\nvelocity = 0, %.4g\nspace = entry\nroot = replace\n" % (i, a, b, v)
        F.put_state(folder, "reactions" if name in KEYS else "states", name, text)
        F.put_clip(folder, name, 'clip = "%s"\nblend_frames = %d' % (name, {"tk_wall_splat": 8, "tk_wall_hit": 4}.get(name, 2)))
        labels[name] = label
    p = os.path.join(folder, "states", "tk_wall_down.festate")
    G.write(p, open(p, encoding="utf-8").read().replace("frames = %d" % F.WALL_DOWN, "frames = %d" % DOWN))
    rules = os.path.join(folder, "internal", "rules")
    p = os.path.join(rules, "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["reactions"].update(KEYS)
    G.write(p, json.dumps(d, indent=2))
    p = os.path.join(rules, "32-surface_reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["surface_reactions"]["wall_medium"] = "tk_wall_splat"
    G.write(p, json.dumps(d, indent=2))
    return labels
